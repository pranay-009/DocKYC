
import os
from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
load_dotenv()

os.environ["GOOGLE_API_KEY"] = os.getenv("API_KEY")
class LLM():

    llm = init_chat_model("google_genai:gemini-2.0-flash")
    