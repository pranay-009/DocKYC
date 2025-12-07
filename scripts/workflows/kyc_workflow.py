# src/workflow/workflow.py

import os, json, re, traceback
from scripts.workflows.state import KYCState, KYCFields
from scripts.workflows.llm import LLM
from langgraph.graph import StateGraph, END
from scripts.tools.ocr.ocr import ocr_extraction
from scripts.tools.database.insert import insert_to_db
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver
# from scripts.redis.checkpointer import RedisCheckpointer
from langgraph.checkpoint.redis.aio import AsyncRedisSaver
from langgraph.store.redis.aio import AsyncRedisStore
from langchain_core.runnables import RunnableConfig
import redis.asyncio as redis

# ---------------------------------------------------
# NODE 1: START CHAT
# ---------------------------------------------------
# ---------------------------------------------------
# NODE 7: ASK USER FOR NEXT ACTION
# ---------------------------------------------------
DB_URI = "redis://localhost:6379"

async def next_action(state: KYCState,config):
    ws = config["configurable"]["ws"]  # safe!

    # ws = state["ws"]

    await ws.send_text("Would you like to do anything else?")
    await ws.send_text("Options: Add Document / Retrieve / Exit")

    user_input = (await ws.receive_text()).lower().strip()

    # Save the user's next intent
    if "add" in user_input:
        return {"next": "router", "user_intent": "add_document"}

    if "retrieve" in user_input:
        return {"next": "retrieve_data"}

    # default = exit
    await ws.send_text("👋 Thank you! Ending the session.")
    return {"next": END}


async def retrieve_data(state: KYCState,config):
    ws = config["configurable"]["ws"]  # safe!

    # ws = state["ws"]

    await ws.send_text("📄 Retrieval feature coming soon!")
    return {"next": END}


async def start_chat(state: KYCState,config):
    # ws = state["ws"]
    ws = config["configurable"]["ws"]  # safe!

    await ws.send_text("👋 Hi there! I can help you with KYC tasks.")
    await ws.send_text("Choose one: Add Document / Check Status / Exit")

    user_input = await ws.receive_text()

    if "add" in user_input.lower():

        return {
            "user_intent": "add_document",
            "exit": False
        }

    elif "status" in user_input.lower():
        await ws.send_text("📄 Status feature coming soon!")
        return {"exit": True}

    else:
        await ws.send_text("👋 Goodbye!")
        return {"exit": True}


# ---------------------------------------------------
# NODE 2: ROUTER
# ---------------------------------------------------

async def router(state: KYCState,config):
    # ws = config["configurable"]["ws"]  # safe!

    intent = state.get("user_intent")
 
    if intent == "add_document":
        return {"next": "add_document"}
    elif intent == "check_status":
        return {"messages": [AIMessage(content="📄 Status feature coming soon!")],"next":END,"exit": True}
    else:
        return {"messages": [AIMessage(content="👋 Goodbye!")],"next":END,"exit": True}



# ---------------------------------------------------
# NODE 3: ADD DOCUMENT
# ---------------------------------------------------
async def end_chat(state:KYCState,config):
    #  ws = state["ws"]
     ws = config["configurable"]["ws"]  # safe!

     await ws.send_text("Ending the Conversation")
     return {"next":END}

async def add_document(state: KYCState,config):
    ws = config["configurable"]["ws"]  # safe!

    # ws = state["ws"]

    await ws.send_text("Which document do you want to add? (Aadhaar / PAN / Passport)")
    doc_type = (await ws.receive_text()).lower()

    await ws.send_text("Please provide the file path:")
    file_path = await ws.receive_text()

    # 👇 Store in existing state instead of replacing
    state["file_path"] = file_path
    state["document_type"] = doc_type

    # if "aadhaar" in doc_type or "pan" in doc_type:
    #     return {
    #         "next": "field_extraction"
    #     }
    if "aadhaar" in doc_type:
        return {"document_type": "aadhaar", "next": "field_extraction","file_path": file_path,"document_type": doc_type,}
    elif "pan" in doc_type:
        return {"document_type": "pan", "next": "field_extraction","file_path": file_path,"document_type": doc_type,}
    else:
        await ws.send_text("⚠️ Unsupported document type.")

        return {"document_type": "unknown", "messages": [AIMessage(content="⚠️ Unsupported document type")],"file_path": file_path,"next": END}


    # await ws.send_text("⚠️ Unsupported document type.")
    # return {"next": END}


# ---------------------------------------------------
# NODE 4: FIELD EXTRACTION
# ---------------------------------------------------

async def field_extraction(state: KYCState,config):
    ws = config["configurable"]["ws"]  # safe!
    # ws = state["ws"]

    file_path = state.get("file_path")

    if not os.path.exists(file_path):
        await ws.send_text("File path does not exist.")
        return {"next": "end_chat"}

    raw_text = ocr_extraction(file_path)
    await ws.send_text(f"📄 OCR Extracted:\n{raw_text}")

    system_prompt = (
        "You are a KYC assistant that extracts structured KYC data from raw OCR text. "
        "Return a JSON object with exactly these fields: name, unique_id_number, dob. "
        "Ensure date format is YYYY-MM-DD."
    )

    user_prompt = f"Extract the required information from the following text:\n\n{raw_text}"

    response = LLM.llm.invoke([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ])

    clean_response = re.sub(r"```(json)?", "", response.content).strip()

    try:
        data = json.loads(clean_response)
        parsed = KYCFields(**data)

        return {
            "structured_json": parsed,
            "next": "validate_response",
            "go_back": False
        }

    except Exception:
        await ws.send_text("⚠️ LLM returned invalid JSON.")
        traceback.print_exc()
        return {
            "structured_json": {},
            "next": "validate_response",
            "go_back": False
        }


# ---------------------------------------------------
# NODE 5: VALIDATE
# ---------------------------------------------------

async def validate_response(state: KYCState,config):
    # ws = state["ws"]
    ws = config["configurable"]["ws"]  # safe!

    retries = state.get("retries", 0)
    structured_json = state.get("structured_json")

    await ws.send_text(f"Here is the extracted data:\n{json.dumps(structured_json, indent=2)}")
    await ws.send_text("Is this correct? (yes/no)")

    reply = await ws.receive_text()

    if reply.lower() == "yes":
        return {
            "exit": False,
            "go_back": False,
            "next": "db_insert"
        }

    if retries < 2:
        return {
            "retries": retries + 1,
            "go_back": True,
            "next": "field_extraction"
        }
    
    else:
        await ws.send_text("Failed Validating the retival process.... ")
        await ws.send_text("Do you want to restart the process?  (yes/no)")
        reply = await ws.receive_text()

        if reply.lower() == "yes":
            return {
                "exit": False,
                "go_back": True,
                "next": "add_document"

            }
        else:

            return {
                "exit": True,
                "go_back": False,
                "next": "end_chat"

            }       


        # return {"exit": True}


# ---------------------------------------------------
# NODE 6: INSERT TO DB
# ---------------------------------------------------

async def db_insert(state: KYCState,config):
    # ws = state["ws"]
    ws = config["configurable"]["ws"]  # safe!

    data = state.get("structured_json",{})

    ok = insert_to_db(data, "kyc_data")

    if ok:
        await ws.send_text("📥 Data saved successfully!")
    else:
        await ws.send_text("⚠️ Database insert failed.")

    return {}


# ---------------------------------------------------
# BUILD WORKFLOW GRAPH
# ---------------------------------------------------

def create_kyc_workflow():
    # checkpointer = RedisCheckpointer(redis_client)
    workflow = StateGraph(KYCState, asynchronous=True)


    workflow.add_node("start_chat", start_chat)
    workflow.add_node("router", router)
    workflow.add_node("add_document", add_document)
    workflow.add_node("field_extraction", field_extraction)
    workflow.add_node("validate_response", validate_response)
    workflow.add_node("db_insert", db_insert)
    workflow.add_node("next_action", next_action)
    workflow.add_node("retrieve_data", retrieve_data)   # only if using
    workflow.add_node("end_chat", end_chat)

    workflow.set_entry_point("start_chat")

    workflow.add_edge("start_chat", "router")
    workflow.add_conditional_edges("router", lambda s: s.get("next"))
    workflow.add_edge("add_document", "field_extraction")
    workflow.add_edge("field_extraction", "validate_response")

    # workflow.add_conditional_edges(
    #     "validate_response",
    #     lambda s: (
    #         "field_extraction"
    #         if s.get("go_back")
    #         else ("db_insert" if not s.get("exit") else END)
    #     )
    # )
    workflow.add_conditional_edges(
        "validate_response",
        lambda s: (
            s.get("next")
            if s.get("go_back")
            else ("db_insert" if not s.get("exit") else "end_chat")
        )
    )


    # workflow.add_edge("db_insert", END)
    workflow.add_edge("db_insert", "next_action")
    workflow.add_conditional_edges(
        "next_action",
        lambda s: s.get("next", "end_chat")
    )

    memory= MemorySaver()
    return workflow.compile(checkpointer=memory)
