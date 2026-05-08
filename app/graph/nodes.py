# app/nodes.py

import json
import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI

from app.graph.state import AgentState
from app.prompts import INTENT_PROMPT, ANSWER_PROMPT
from app.tools import get_country_data
from app.services.parser import extract_fields
load_dotenv()


llm = ChatOpenAI(
    model="gpt-4.1-mini",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
    streaming=True
)

llm_0 = ChatOpenAI(
    model="gpt-4.1-mini",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY"),
    streaming=False
)



SUPPORTED_FIELDS = [
    "tld",
    "cca2",
    "ccn3",
    "cca3",
    "cioc",
    "independent",
    "status",
    "unMember",
    "idd",
    "capital",
    "altSpellings",
    "region",
    "subregion",
    "landlocked",
    "area",
    "maps",
    "population",
    "fifa",
    "car",
    "timezones",
    "continents",
    "flag",
    "name",
    "currencies",
    "languages",
    "latlng",
    "demonyms",
    "translations",
    "gini",
    "flags",
    "coatOfArms",
    "startOfWeek",
    "capitalInfo",
    "postalCode"
]


def _conversation_history(messages, current_query: str) -> str:
    if not messages:
        return "No prior conversation."

    rows = []
    for message in messages:
        content = getattr(message, "content", "")
        if isinstance(content, list):
            parts = []
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    parts.append(part.get("text", ""))
            content = "".join(parts)
        if not isinstance(content, str):
            continue

        text = content.strip()
        if not text:
            continue
        if text == current_query.strip():
            continue
        if text.startswith("Extracted fields:"):
            continue
        if text == "Country API called successfully.":
            continue

        role = "User" if isinstance(message, HumanMessage) else "Assistant"
        rows.append(f"{role}: {text}")

    if not rows:
        return "No prior conversation."

    return "\n".join(rows[-8:])


def intent_extraction_node(state: AgentState):

    query = state["user_query"]
    history = _conversation_history(state.get("messages", []), query)

    messages = [
        HumanMessage(
            content=(
                f"{INTENT_PROMPT}\n\n"
                f"Conversation History:\n{history}\n\n"
                f"User Query:\n{query}"
            )
        )
    ]

    response =  llm_0.invoke(messages)

    try:
        parsed = json.loads(response.content)

        country = parsed.get("country")
        fields = parsed.get("fields", [])

        return {
            "country": country,
            "fields": fields,
        }

    except Exception as e:
        return {
            "error": f"Intent parsing failed: {str(e)}"
        }


def validation_node(state: AgentState):

    country = state.get("country")
    fields = state.get("fields", [])
    print(f"Validating country: {country}, fields: {fields}")

    if not country:
        return {
            "error": "Country not identified."
        }

    invalid_fields = [
        f for f in fields
        if f not in SUPPORTED_FIELDS
    ]

    if invalid_fields:
        return {
            "error": f"Unsupported fields: {invalid_fields}"
        }

    return {}


def tool_node(state: AgentState):

    country = state["country"]

    data = get_country_data(country)
    print(f"API response for {country}: {data}")

    if isinstance(data, dict) and data.get("__error__"):
        return {
            "error": data["__error__"]
        }

    if not data:
        return {
            "error": f"Country '{country}' not found."
        }

    return {
        "api_response": data,
    }


def extraction_node(state: AgentState):

    api_response = state["api_response"]
    fields = state["fields"]

    extracted = extract_fields(
        api_response,
        fields
    )
    print(f"Extracted data: {extracted}")

    return {
        "extracted_data": extracted
    }


async def answer_node(state: AgentState):

    query = state["user_query"]
    data = state["extracted_data"]
    history = _conversation_history(state.get("messages", []), query)

    prompt = ANSWER_PROMPT.format(
        query=query,
        data=json.dumps(data, indent=2)
    )
    prompt = (
        f"Conversation History:\n{history}\n\n"
        f"{prompt}"
    )

    chunks = []
    async for chunk in llm.astream([HumanMessage(content=prompt)]):
        text = chunk.content
        if isinstance(text, str):
            chunks.append(text)
        elif isinstance(text, list):
            for part in text:
                if isinstance(part, dict) and part.get("type") == "text":
                    chunks.append(part.get("text", ""))

    final_answer = "".join(chunks)
    print(f"Generated answer: {final_answer}")

    return {
        "final_answer": final_answer,
        "messages": [
            AIMessage(content=final_answer)
        ]
    }


def error_node(state: AgentState):

    return {
        "final_answer": f"Error: {state['error']}"
    }
