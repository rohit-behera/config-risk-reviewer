from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
)

response = llm.invoke(
    "Explain what a network configuration diff is in two sentences."
)

print(response.text)
print("\nToken usage:", response.usage_metadata)