import os
from dotenv import load_dotenv
from neo4j import GraphDatabase
from google import genai

load_dotenv()

# Test Gemini
print("Testing Gemini...")
client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Say hello in one sentence."
)
print("Gemini:", response.text)

# Test Neo4j
print("\nTesting Neo4j...")
import requests
from requests.auth import HTTPBasicAuth

url = "https://2ad27684.databases.neo4j.io/db/neo4j/query/v2"
auth = HTTPBasicAuth("neo4j", os.getenv("NEO4J_PASSWORD"))
payload = {"statement": "RETURN 1 as num"}
headers = {"Content-Type": "application/json"}

response = requests.post(url, json=payload, headers=headers, auth=auth)
print("Status code:", response.status_code)
print("Response:", response.json())
if response.status_code == 200:
    print("Neo4j: Connected successfully!")