# server.py
from fastapi import FastAPI, WebSocket
import uuid
import uvicorn
from scripts.workflows.kyc_workflow import create_kyc_workflow
from langgraph.graph import END

app = FastAPI()
workflow = create_kyc_workflow()

@app.websocket("/ws")
async def chat_socket(ws: WebSocket):
    await ws.accept()
    session_id = ws.headers.get("X-Session-ID")
    if not session_id:
        session_id = str(uuid.uuid4())

    # initial conversation state
    state = {
        "messages": [],
        "retries": 0,
        # "ws": ws
    }
    print("SESSION:", session_id)
    # Streaming execution of LangGraph workflow
    async for event in workflow.astream(state,config={
                                                        "configurable": {
                                                            "thread_id": session_id,
                                                            "ws": ws    # allowed because config is NOT serialized
                                                        }
                                                    }):
        state_snapshot = workflow.get_state({
            "configurable": {
                "thread_id": session_id
            }
        })
        print("🟦 FULL ACCUMULATED STATE:", state_snapshot.values)
        if event == END:
            break

    await ws.send_text("__END__")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
