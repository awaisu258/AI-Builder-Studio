import json
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessageChunk
from langchain_nvidia import ChatNVIDIA
from .rag.tools import retrieve_chunks

load_dotenv()


def invoke_agent(prompt):
    llm = ChatNVIDIA(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=os.environ.get("NVIDIA_API_KEY"),
        model="nvidia/nemotron-3.5-super-vl-120b-a12b",
    )

    agent = create_agent(model=llm, tools=[retrieve_chunks], system_prompt="you are a helpful assistant that should be able to answer all the queries related to personal project which is related to job hunt to Pros the user to know anything about the project or system design, any architecture. Use the tools available to retrieve relevant chunks from the tools and have some grounded sources responses. Do not fabricate or hallucinate the responses on your own. Use the fabricated, use the grounded sources which is retrieved from the rack system and do not add some any placeholders which are not correct")
    return agent.stream({"messages": [{"role": "user", "content": prompt}]}, stream_mode="messages")


def generate_response(response, is_answering=False):
    for passage in response:
        for msg in passage:
            if not isinstance(msg, AIMessageChunk):
                continue

            # 1. Stream reasoning/thinking tokens
            reasoning = msg.additional_kwargs.get("reasoning_content")
            if reasoning:
                print("\n\n--- Reasoning ---\n",reasoning, flush=True)
                yield json.dumps({"type": "thinking", "message": reasoning}) + "\n"

            # 2. Stream main response tokens
            if msg.content:
                if not is_answering:
                    print("\n\n--- Answer ---\n",msg.content, flush=True)
                    is_answering = True
                yield json.dumps({"type": "answer", "message": msg.content}) + "\n"
