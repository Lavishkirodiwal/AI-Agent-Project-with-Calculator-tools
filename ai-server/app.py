from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
import requests
import logging
import os
import json
# from fastapi.responses import StreamingResponse

load_dotenv()

app = FastAPI(title="AI Agent Server")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

ChatHistory=[]

# Initilize OPENROUTER API to communicate with openrouter AI models 
client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

# define model name which goona process user request but openrouter uses multiple llm/models so we define openrouter/free which means openrouter understand we want to use its free models and then openroute llm automatic allocate any model to us
MODEL = os.getenv("MODEL_NAME", "openrouter/free")


# calculator API route/path
CALCULATOR_URL = "http://127.0.0.1:5000"


# --------------------------------
# 1. AVAILABLE AI TOOLS:- developer define tools and there names then send these tools with message so that llm decide which tool want to call and gave (toolname and arguments) in response then execute_tool function execute tool_call and give response
# --------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "sum",
            "description": "Add two numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"}
                },
                "required": ["a", "b"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "minus",
            "description": "Subtract b from a.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"}
                },
                "required": ["a", "b"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "multiply",
            "description": "Multiply two numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"}
                },
                "required": ["a", "b"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "divide",
            "description": "Divide a by b.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"}
                },
                "required": ["a", "b"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_status",
            "description": "Check calculator server status.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_history",
            "description": "Get calculator calculation history.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]


# --------------------------------
# 2. TOOL EXECUTION:-   execute tools only those are available.
# --------------------------------

def execute_tool(tool_name, arguments):

    logger.info(f"TOOL SELECTED: {tool_name}")
    logger.info(f"TOOL ARGUMENTS: {arguments}")

    if tool_name in ["sum", "minus", "multiply", "divide"]:
        #call calculator features APIs
        response = requests.post(
            f"{CALCULATOR_URL}/{tool_name}",
            json=arguments,
            timeout=5
        )

    elif tool_name == "get_status":
        # call status API to check is that calculator server is running or not
        response = requests.get(
            f"{CALCULATOR_URL}/status",
            timeout=5
        )

    elif tool_name == "get_history":
        # call history API to get last/recent calculations.
        response = requests.get(
            f"{CALCULATOR_URL}/history",
            timeout=5
        )

    else:
        raise ValueError("Unknown tool")

    response.raise_for_status()

    result = response.json()

    logger.info(f"CALCULATOR RESPONSE: {result}")

    return result


# --------------------------------
# 3. CHAT REQUEST:- get message from user
# --------------------------------

class ChatRequest(BaseModel):
    message: str


# --------------------------------
# 4. AI AGENT:- Main function for recieve request, communicate with llm, execute tool_calls, generate response
# --------------------------------

@app.post("/chat")
def chat(request: ChatRequest):

    logger.info("=" * 45)
    logger.info("NEW USER REQUEST")
    logger.info(f"USER: {request.message}")


    # message for AI model
    messages = [
        {
            # System message defines the AI agent's role,
            # available tools, and instructions for tool usage.
            # It guides the LLM on when to use calculator tools,
            # how to process requests, and how to generate final responses.
            "role": "system",
            "content": """
            You are an AI Calculator Agent.
            
            You can use these tools:
            sum, minus, multiply, divide,
            get_status, get_history.

            Rules:
            1. Understand the user's request.
            2. Use calculator tools whenever calculation
               or calculator information is required.
            3. Never invent calculation results.
            4. For multiple operations, execute them
               in the correct sequence.
            5. Use previous tool results when needed.
            6. Explain the final result clearly.
            """
        },
        *ChatHistory,
        # In message, AI recieve user message also so that AI can decide whether to generate response or call tools 
        {
            "role": "user",
            "content": request.message
        }
    ]

    try:
        # Agent Execution Loop:
        # The agent repeatedly communicates with the LLM until it generates a final response or reaches the maximum allowed steps.
        
        # Example:
        # User asks: "Get the last calculation result and add 10 to it."
        # Step 1: LLM requests the get_history tool then python/LLM executes get_history and send result(100 is last calculation qand add 10 to it) back.
        # Step 2: LLM requests the sum tool using the history result and 10 then python exexutes tool_call sum and send result(110) back.
        # Step 3: LLM generates the final response using the tool results and because of there is no other tool_call so steps loop goona terminate.
        for step in range(5):

            logger.info(f"AGENT THINKING: STEP {step + 1}")

            # call openrouter api and send request and get response where assistant message describe tool_calls and arguments and sequence of request/tool_calls
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto"
            )

            assistant_message = response.choices[0].message

            # No tool requested:- If recieve any no tool_call required message form user or assistant then LLM generate final response.
            if not assistant_message.tool_calls:

                answer = assistant_message.content

                logger.info("FINAL RESPONSE GENERATED")
                logger.info(f"AI: {answer}")
                ChatHistory.append({
                    "role": "user",
                    "content": request.message
                })
                ChatHistory.append({
                    "role": "assistant",
                    "content": answer
                })
                return {
                    "user_message": request.message,
                    "ai_response": answer,
                    "model": response.model
                }

            # Add assistant tool call to conversation:- add tool_calls in message
            messages.append(
                assistant_message.model_dump(exclude_none=True)
            )

            # Execute every requested tool :- execute tools, send requests to tools and get result
            for tool_call in assistant_message.tool_calls:

                # get tool_call name from assistant message
                tool_name = tool_call.function.name

                # get arguments from assistent message
                arguments = json.loads(
                    tool_call.function.arguments
                )

                logger.info(
                    f"EXECUTING TOOL: {tool_name}"
                )

                # call execute_tool() for execute tool_calls where requests are tool_name and argument like a,b 
                result = execute_tool(
                    tool_name,
                    arguments
                )

                # Send result back to LLM
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result)
                })

        raise HTTPException(
            status_code=400,
            detail="Maximum agent steps reached"
        )

    except HTTPException:
        raise

    except Exception as e:

        logger.exception("AGENT EXECUTION FAILED")

        raise HTTPException(
            status_code=502,
            detail=str(e)
        )

# Show is that server is on or not same as /status 
@app.get("/")
def home():
    return {
        "message": "AI Agent Server is running"
    }

# Show is that ai server is running or not 
@app.get("/status")
def status():
    return {
        "ai_server": "running",
        "model": MODEL
    }


@app.get("/history")
def status():
    return {
        "ai_server": "running",
        "history": ChatHistory 
    }



# # --------------------------------
# # 5. SSE EVENT HELPER
# # --------------------------------

# def sse_event(event_name, data):
#     return (
#         f"event: {event_name}\n"
#         f"data: {json.dumps(data)}\n\n"
#     )


# # --------------------------------
# # 6. LIVE AGENT ACTIVITY
# # --------------------------------

# @app.post("/chat/stream")
# def chat_stream(request: ChatRequest):

#     def generate():

#         logger.info("=" * 45)
#         logger.info("LIVE AGENT SESSION STARTED")

#         yield sse_event("activity", {
#             "agent": "System",
#             "message": "User request received"
#         })

#         messages = [
#             {
#                 "role": "system",
#                 "content": """
#                 You are an AI Calculator Agent.

#                 Available tools:
#                 sum, minus, multiply, divide,
#                 get_status, get_history.

#                 Use tools whenever required.
#                 Never invent calculation results.
#                 Execute dependent operations in order.
#                 """
#             },
#             {
#                 "role": "user",
#                 "content": request.message
#             }
#         ]

#         try:

#             yield sse_event("activity", {
#                 "agent": "Orchestrator",
#                 "message": "Analyzing user request"
#             })

#             for step in range(5):

#                 logger.info(f"AGENT STEP {step + 1}")

#                 yield sse_event("activity", {
#                     "agent": "LLM",
#                     "message": f"Analyzing request - Step {step + 1}"
#                 })

#                 response = client.chat.completions.create(
#                     model=MODEL,
#                     messages=messages,
#                     tools=TOOLS,
#                     tool_choice="auto"
#                 )

#                 assistant_message = response.choices[0].message

#                 if not assistant_message.tool_calls:

#                     answer = assistant_message.content or ""

#                     logger.info("FINAL RESPONSE GENERATED")

#                     yield sse_event("final", {
#                         "answer": answer,
#                         "model": response.model
#                     })

#                     yield sse_event("done", {
#                         "status": "completed"
#                     })

#                     return

#                 messages.append(
#                     assistant_message.model_dump(
#                         exclude_none=True
#                     )
#                 )

#                 for tool_call in assistant_message.tool_calls:

#                     tool_name = tool_call.function.name

#                     arguments = json.loads(
#                         tool_call.function.arguments
#                     )

#                     yield sse_event("activity", {
#                         "agent": "Calculator Agent",
#                         "message": f"Selected tool: {tool_name}",
#                         "arguments": arguments
#                     })

#                     yield sse_event("activity", {
#                         "agent": "Calculator Agent",
#                         "message": "Accessing Calculator Server API"
#                     })

#                     logger.info(f"EXECUTING TOOL: {tool_name}")

#                     result = execute_tool(
#                         tool_name,
#                         arguments
#                     )

#                     yield sse_event("result", {
#                         "tool": tool_name,
#                         "result": result
#                     })

#                     messages.append({
#                         "role": "tool",
#                         "tool_call_id": tool_call.id,
#                         "content": json.dumps(result)
#                     })

#                     yield sse_event("activity", {
#                         "agent": "Response Agent",
#                         "message": "Tool result received. Preparing response context."
#                     })

#             yield sse_event("error", {
#                 "message": "Maximum agent steps reached"
#             })

#         except Exception as e:

#             logger.exception("LIVE AGENT ERROR")

#             yield sse_event("error", {
#                 "message": str(e)
#             })

#     return StreamingResponse(
#         generate(),
#         media_type="text/event-stream",
#         headers={
#             "Cache-Control": "no-cache",
#             "X-Accel-Buffering": "no"
#         }
#     )
