# 🤖 Agentic Browser AI for QA Testing

A production-grade **agentic browser AI system** designed for autonomous QA testing and complex browser-based task execution. Powered by Steel.dev, browser-use, LangGraph, and Claude Sonnet 4.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![LangGraph](https://img.shields.io/badge/LangGraph-Multi_Agent-green.svg)
![Steel.dev](https://img.shields.io/badge/Steel.dev-Browser_Sessions-orange.svg)

---

## 🎯 Overview

This system enables:
- **Autonomous QA Testing**: Execute test scenarios described in natural language
- **Multi-Step Workflows**: Handle 10-30 step sequences with form submissions, data extraction, and verification
- **Self-Correction**: Automatically adapt to minor UI changes and recover from common failures
- **Deep Observability**: Console errors, network monitoring, performance metrics
- **Task Learning**: Record successful workflows for reuse

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    subgraph API["🌐 API Layer"]
        FastAPI["FastAPI + WebSocket"]
        Streaming["Vercel AI SDK Streaming"]
    end
    
    subgraph Orchestration["🧠 Multi-Agent Orchestration (LangGraph)"]
        direction LR
        Planner["📋 Planner<br/><i>Decompose</i>"]
        Navigator["🧭 Navigator<br/><i>Execute</i>"]
        Observer["👁️ Observer<br/><i>Monitor</i>"]
        Analyst["📊 Analyst<br/><i>Report</i>"]
    end
    
    subgraph Controller["🎮 Browser Interaction Layer"]
        SessionController["SessionAwareController"]
        Memory["Memory Context"]
        Goals["Goal History"]
        Actions["Action History"]
    end
    
    subgraph Browser["🌍 Browser Infrastructure"]
        Steel["Steel.dev<br/><i>Managed Sessions</i>"]
        BrowserUse["browser-use<br/><i>LLM Abstraction</i>"]
        CustomActions["Custom Actions"]
    end
    
    subgraph JSLayer["⚡ JavaScript Injection"]
        Network["Network Monitor"]
        Console["Console Capture"]
        Perf["Performance Metrics"]
        Layout["Layout Anomalies"]
    end
    
    subgraph Storage["💾 Persistence"]
        Supabase["Supabase PostgreSQL"]
        Cloudflare["Cloudflare R2"]
    end
    
    API --> Orchestration
    Orchestration --> Controller
    Controller --> Browser
    Browser --> JSLayer
    Orchestration --> Storage
```

---

## 🔄 Agent Workflow

```mermaid
stateDiagram-v2
    [*] --> Plan
    Plan --> Navigate : Task decomposed
    Navigate --> Observe : Action executed
    Observe --> Navigate : More steps
    Observe --> Reflect : Step failed
    Reflect --> Navigate : Retry
    Observe --> Analyze : Task complete
    Observe --> Finalize : Critical failure
    Analyze --> Finalize : Report generated
    Finalize --> [*]
```

---

## 🧩 Module Architecture

| Module | Description | Key Components |
|--------|-------------|----------------|
| **🔌 Steel Session Manager** | Browser session lifecycle | Session creation, CDP URLs, health checks |
| **🎮 Custom Controller** | Extended browser-use controller | Memory management, goal tracking, custom actions |
| **⚡ JS Injection** | Real-time page monitoring | Network intercept, console capture, performance |
| **🧠 Multi-Agent Orchestration** | LangGraph state machine | Planner, Navigator, Observer, Analyst |
| **💾 Persistence Layer** | Data storage | Supabase (PostgreSQL), Cloudflare R2 |
| **🌐 API & Streaming** | External interface | FastAPI, WebSocket, Vercel AI SDK |

---

## 📂 Project Structure

```
src/
├── agents/          # Multi-agent implementations (Planner, Navigator, Observer, Analyst)
├── api/             # FastAPI endpoints and WebSocket handlers
├── controller/      # SessionAwareController with memory & state management
├── infrastructure/  # Steel.dev session management
├── llm/             # LLM configurations (Claude Sonnet 4)
├── monitoring/      # JavaScript injection and page monitoring
└── persistence/     # Supabase and Cloudflare R2 integrations

tests/               # Comprehensive test suites
research/            # Research documentation
```

---

## 🔧 Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **LLM** | Claude Sonnet 4 | Primary reasoning engine |
| **Orchestration** | LangGraph | Stateful multi-agent workflows |
| **Browser** | Steel.dev | Managed browser sessions with CAPTCHA solving |
| **Abstraction** | browser-use | LLM-friendly browser control |
| **Database** | Supabase (PostgreSQL) | Session data, workflows, anomalies |
| **Object Storage** | Cloudflare R2 | Screenshots and execution logs |
| **API** | FastAPI + WebSocket | Real-time streaming execution |

---

## ⚡ Quick Start

### Prerequisites

- Python 3.11+
- Steel.dev API key
- Azure OpenAI or Anthropic API key
- Supabase project

### Installation

```bash
# Clone the repository
git clone https://github.com/Sher110106/das.git
cd das

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys
```

### Configuration

Create a `.env` file with:

```env
STEEL_API_KEY=your_steel_api_key
AZURE_OPENAI_ENDPOINT=your_endpoint
AZURE_OPENAI_API_KEY=your_api_key
AZURE_OPENAI_API_VERSION=2025-04-01-preview
AZURE_OPENAI_DEPLOYMENT=gpt-5-mini
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
```

### Run Tests

```bash
pytest tests/ -v
```

---

## 📊 Database Schema

```mermaid
erDiagram
    SESSIONS ||--o{ ACTIONS : contains
    SESSIONS ||--o{ ANOMALIES : detects
    SESSIONS ||--o{ REPORTS : generates
    
    SESSIONS {
        uuid id PK
        text task_id
        text steel_session_id
        text status
        timestamptz created_at
        int total_actions
        int total_errors
    }
    
    ACTIONS {
        uuid id PK
        uuid session_id FK
        text action_name
        jsonb action_params
        text result
        int step_number
    }
    
    ANOMALIES {
        uuid id PK
        uuid session_id FK
        text anomaly_type
        text severity
        text page_url
        jsonb details
    }
    
    WORKFLOWS {
        uuid id PK
        text name
        text domain
        jsonb steps
        int execution_count
        vector embedding
    }
```

---

## 🤖 Agent Details

### Planner Agent
- **Role**: Task decomposition and goal management
- **Temperature**: 0.3 (balanced creativity)
- **Output**: Ordered list of atomic steps

### Navigator Agent
- **Role**: Browser action execution
- **Temperature**: 0.1 (precision-focused)
- **Output**: Action results and state changes

### Observer Agent
- **Role**: Real-time monitoring and anomaly detection
- **Temperature**: 0.0 (deterministic)
- **Output**: Anomalies, metrics, and health status

### Analyst Agent
- **Role**: Report generation and pattern correlation
- **Temperature**: 0.2 (analytical)
- **Output**: Actionable QA reports

---

## 📈 Success Metrics

| Metric | MVP Target |
|--------|------------|
| Task Success Rate | 70% |
| Auto-Recovery Rate | 50% |
| Avg Task Latency (10 steps) | 90s |
| Max Workflow Length | 30 steps |
| Console Error Detection | 100% |

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 👤 Author

Built with ❤️ for autonomous QA testing.
