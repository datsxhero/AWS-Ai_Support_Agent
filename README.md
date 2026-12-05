# AI-Powered Customer Support Agent

**Udacity AWS AI Engineering Nanodegree — Project 2**

[English](README.md) | [繁體中文](README_zh-TW.md)

An AI-powered customer support agent built with **Amazon Bedrock AgentCore** and the **Strands Agents SDK**. The project integrates external tools, retrieval-augmented generation (RAG), persistent memory, code execution, and web browsing to support multi-turn customer service conversations.

This project was completed as part of the Udacity AWS AI Engineering Nanodegree. It is based on Udacity-provided starter code, with my own implementation, modifications, and debugging.

---

## 1. Project Overview

The goal of this project is to build an intelligent customer support agent for a fictional e-commerce platform.

Instead of relying only on a language model's generated responses, the agent connects to external services and data sources to perform customer support tasks.

### Key Features

| Feature | Description | AWS Service / Technology |
|---|---|---|
| Order Tracking | Retrieve order and shipping information | AWS Lambda, AgentCore Gateway |
| Refund Processing | Submit refund requests through backend tools | AWS Lambda, AgentCore Gateway |
| Product & Policy Q&A | Retrieve relevant product and policy information | Amazon Bedrock Knowledge Bases, RAG |
| Cross-Session Memory | Retain customer information and preferences across sessions | Amazon Bedrock AgentCore Memory |
| Loyalty Discount Calculation | Execute discount calculations in a code sandbox | AgentCore Code Interpreter |
| Web Browsing | Access live web content through a browser tool | AgentCore Browser |

## 2. Architecture

The agent uses Strands Agents SDK as its orchestration layer and Amazon Bedrock AgentCore as its runtime and tool-integration environment.

```mermaid
flowchart TB
    U[Customer] --> R[AgentCore Runtime]
    R --> A[Strands Agent]

    A --> G[AgentCore Gateway]
    G --> L1[Order Tracker Lambda]
    G --> L2[Refund Processor Lambda]

    A --> K[Knowledge Base Retrieval]
    K --> KB[Amazon Bedrock Knowledge Base]

    A --> M[AgentCore Memory]
    A --> CI[Code Interpreter]
    A --> B[AgentCore Browser]

    L1 --> AP[Order Tracking API]
    L2 --> AP
```

### Architecture Components

- **AgentCore Runtime:** Hosts the deployed customer support agent.
- **Strands Agents SDK:** Coordinates the agent's reasoning, tools, and conversation flow.
- **AgentCore Gateway:** Exposes external backend functions through MCP.
- **AWS Lambda:** Provides order tracking and refund-processing functions.
- **Amazon Bedrock Knowledge Bases:** Supplies product and policy information through retrieval.
- **AgentCore Memory:** Supports customer context retrieval and cross-session memory.
- **AgentCore Code Interpreter:** Executes loyalty discount calculations in a sandbox.
- **AgentCore Browser:** Enables web browsing and retrieval of live web information.

## 3. Technology Stack

| Category | Technology |
|---|---|
| Language | Python |
| Agent Framework | Strands Agents SDK |
| AI Model | Amazon Nova 2 Lite |
| Agent Runtime | Amazon Bedrock AgentCore Runtime |
| Tool Integration | AgentCore Gateway, Model Context Protocol (MCP) |
| Serverless Functions | AWS Lambda |
| API Integration | Amazon API Gateway |
| Knowledge Retrieval | Amazon Bedrock Knowledge Bases |
| Memory | Amazon Bedrock AgentCore Memory |
| Code Execution | AgentCore Code Interpreter |
| Web Access | AgentCore Browser |
| Cloud Monitoring | Amazon CloudWatch |
| Dependency Management | uv |

## 4. Implementation Highlights

### 4.1 Agent Initialization and Runtime

Implemented the agent entry point using `BedrockAgentCoreApp` and `@app.entrypoint`, integrating the Strands Agent with the Bedrock model and AgentCore services.

### 4.2 External Tools through MCP Gateway

Integrated backend Lambda functions through AgentCore Gateway using `MCPClient` and `streamable_http_client`.

The agent can access external tools for:
- Retrieving order information.
- Processing refund requests.

### 4.3 Retrieval-Augmented Generation (RAG)

Implemented `search_knowledge_base` using the Amazon Bedrock Knowledge Base Retrieve API.

Retrieved information provides context for answering product-related and policy-related questions.

### 4.4 Cross-Session Memory

Implemented a custom `MemoryHook` to manage customer context.

The memory workflow includes:
- Retrieving customer information from memory namespaces.
- Adding relevant context to incoming conversations.
- Saving completed customer interactions for future sessions.

This allows the agent to retain information such as customer names and communication preferences across separate sessions.

### 4.5 Loyalty Discount Calculation

Implemented `calculate_loyalty_discount` to execute discount calculations through AgentCore Code Interpreter.

The calculation considers loyalty points, membership tier, order total, and product category.

A fallback calculation path is also included for situations where Code Interpreter is unavailable.

**Example test case:**

| Item | Result |
|---|---:|
| Membership Tier | Gold |
| Order Total | $150 |
| Loyalty Points Before Redemption | 4,250 |
| Points Redeemed | 4,000 |
| Tier Discount | $11 |
| Final Total | $99 |
| Remaining Points | 349 |

The fallback path applies the tier discount without redeeming points, resulting in a $135 total for this test case.

### 4.6 Browser Integration

Integrated AgentCore Browser to allow the agent to retrieve information from live websites rather than relying exclusively on pre-existing knowledge.

## 5. Functional Testing

The project covers six core customer support scenarios.

| Test Scenario | What It Validates |
|---|---|
| Order Tracking | Retrieval of order and shipping information |
| Refund Processing | Backend refund request workflow |
| Knowledge Base (RAG) | Retrieval of product and policy information |
| Cross-Session Memory | Recall of customer information across separate sessions |
| Loyalty Discount | Discount calculation and fallback behavior |
| Browser | Live web browsing capability |

### Selected Test Results

- **Refund Processing:** Corrected refund amount of $139.99 for the tested order.
- **Cross-Session Memory:** Tested recall of customer identity and communication preferences across separate sessions.
- **Loyalty Discount:** Local tests passed for both the normal calculation path and the fallback calculation path.

These results represent project test cases, not a guarantee of production-level accuracy or availability.

## 6. Engineering Challenges and Lessons Learned

During implementation and deployment, several engineering challenges required investigation and troubleshooting.

### AgentCore Runtime and Deployment
- Worked through runtime configuration and deployment issues.
- Investigated differences between the legacy Starter Toolkit and the newer AgentCore CLI.
- Resolved environment and dependency compatibility issues during development.

### Gateway and Tool Integration
- Configured Gateway access to backend Lambda functions.
- Investigated IAM permissions and tool invocation behavior.
- Verified backend behavior rather than relying only on the agent's natural-language response.

### Cross-Session Memory
- Worked with customer identifiers, session identifiers, and memory namespaces.
- Investigated how customer context is retrieved and retained across separate sessions.

### Reliable Business Logic
- Implemented a fallback path for loyalty discount calculations.
- Used local tests to validate calculation behavior under different execution conditions.

These experiences reinforced the importance of backend validation, access control, state management, and reliable tool integration in AI agent development.

## 7. Project Structure

The repository contains the agent implementation, configuration, supporting data, and Lambda functions.

```text
AWS-Ai_Support_Agent/
├── README.md
├── README_zh-TW.md
├── main.py
├── pyproject.toml
├── product_catalog.txt
└── lambda/
    ├── order_tracker.py
    └── refund_processor.py
```

*The structure above highlights the main project components; additional supporting files may be present in the repository.*

## 8. My Contributions

This project was completed using Udacity-provided starter code and project infrastructure.

My work focused on implementing and extending the customer support agent, integrating AWS services, and troubleshooting the deployment and execution workflow.

Key areas of implementation and engineering work include:

- Implementing the Strands-based agent entry point.
- Integrating Gateway tools through MCP.
- Implementing Knowledge Base retrieval.
- Developing cross-session customer memory handling.
- Implementing loyalty discount calculation and fallback behavior.
- Integrating AgentCore Browser.
- Troubleshooting IAM permissions, runtime deployment, and service integration.
- Testing the customer support workflows and validating backend behavior.

The project was not developed entirely from scratch; the distinction between provided starter components and my own implementation is acknowledged.

## 9. Disclaimer

This project was completed as part of the **Udacity AWS AI Engineering Nanodegree**.

The implementation is based on Udacity-provided starter code and learning materials, with my own modifications, implementation work, and troubleshooting.

The project is intended for educational and portfolio demonstration purposes. It is not a production-certified customer support system.

---

## References

- [Amazon Bedrock AgentCore Documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore.html)
- [Strands Agents Documentation](https://strandsagents.com/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [AWS Lambda Documentation](https://docs.aws.amazon.com/lambda/)
