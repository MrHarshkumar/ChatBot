from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from dotenv import load_dotenv
# from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
# from langchain_groq import ChatGroq
from typing import TypedDict, Literal
from langgraph.graph.message import add_messages
import os
from langgraph.checkpoint.memory import MemorySaver
from typing import Annotated
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
groq_api_key = os.getenv("GROQ_API_KEY")
load_dotenv()


llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0.7,
    api_key=groq_api_key
)
# memory = MemorySaver()
# Now we are moving to the sqlite saver memeory
conn = sqlite3.connect(
    "chatbot_checkpoints.db",
    check_same_thread=False
)
# Create SQLite checkpointer
checkpointer = SqliteSaver(conn)

# Initialize database tables
checkpointer.setup()




class ChatState(TypedDict):
    messages: Annotated[list, add_messages]

def chatbot(state: ChatState):

    response = llm.invoke(state["messages"])

    return {
        "messages": [response]
    }
graph = StateGraph(ChatState)

# Add node
graph.add_node("chatbot", chatbot)

# Add edges
graph.add_edge(START, "chatbot")
graph.add_edge("chatbot", END)

# Compile graph
workflow = graph.compile(checkpointer=checkpointer)
# # workflow = graph.compile()
# # workflow

# response = workflow.invoke(
#     {
#         "messages": [
#             HumanMessage(content="Hello! Tell me about Python.")
#         ]
#     },
#     config={
#         "configurable": {
#             "thread_id": "test-123"
#         }
#     }
# )

# print(response)