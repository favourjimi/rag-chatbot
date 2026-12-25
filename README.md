# RAG Chatbot

A chatbot that retrieves source content before answering, so its replies are grounded in that content.

**Live app:** https://favour-rag-chatbot-6640.azurewebsites.net

**Built with:** Python, FastAPI, React, Cohere, Azure App Service

## Architecture

```mermaid
flowchart LR
    U[Browser: React] -->|question| A[FastAPI on Azure App Service]
    A -->|find relevant text| D[Embedded notes]
    D -->|matching text| A
    A -->|question and text| C[Cohere API]
    C -->|answer| A
    A -->|answer| U
```

## Run locally

    pip install -r requirements.txt
    export COHERE_API_KEY="your-key"
    uvicorn main:app --reload

## Test the live app

    bash smoke-test.sh https://favour-rag-chatbot-6640.azurewebsites.net
