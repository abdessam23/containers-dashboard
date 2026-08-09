# from dotenv import load_dotenv
# from google import genai 
# from pydantic import BaseModel
# from langchain_openai import ChatOpenAI

# from langchain_anthropic import ChatAnthropic


# load_dotenv()

# # llm = ChatOpenAI()
# #llm2 = ChatAnthropic(model="claude-sonnet-5")
# llm3 = genai(model= "gemini-Pro")
# response = llm3.invoke("hello how are")

# print(response)

from google import genai
import sys

prompt = sys.argv[1]
client = genai.Client(api_key="AQ.Ab8RN6IiuB2jTCK_lVx4C2YqWG3sxmwGubR20IpSl2iLmyn3NQ")

interaction = client.interactions.create(
    model="gemini-3.6-flash",
    input=prompt
)
print(interaction.output_text)