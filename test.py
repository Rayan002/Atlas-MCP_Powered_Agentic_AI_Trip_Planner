# from langchain_google_genai import ChatGoogleGenerativeAI
import os

# llm = ChatGoogleGenerativeAI( 
#                 model="gemini-2.5-pro",
#                 temperature=0,
#                 google_api_key=os.getenv("GOOGLE_API_KEY")
#             )

# print(llm.invoke("hi"))


# ==============================================================
from langchain_groq import ChatGroq
import dotenv

dotenv.load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# Use your Groq API key here

llm = ChatGroq(
    model="llama-3.1-8b-instant",
    temperature=0,
    api_key=GROQ_API_KEY
)

print(llm.invoke("Hi"))