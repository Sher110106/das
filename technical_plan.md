# Technical Plan: MVP Agentic Browser AI for QA Testing

## Executive Summary

This plan defines the **Minimum Viable Product (MVP)** for a production-grade agentic browser AI system focused on QA testing and complex browser-based task execution. 

**Architecture is validated by Bugzer implementation** - we've already proven this stack works in production.

### Core Stack
- **Steel.dev** for managed browser sessions (CAPTCHA solving, anti-detection)
- **browser-use** for LLM-friendly browser abstraction with custom actions
- **LangGraph** for stateful multi-agent orchestration
- **Claude Sonnet 4** as primary LLM
- **Cloudflare stack** (D1, R2) + **Supabase** (PostgreSQL) for persistence

### Key Learnings from Bugzer
1. **Custom Controller is essential** - default browser-use controller lacks monitoring/observability
2. **JavaScript injection** for real-time metrics beats Playwright APIs
3. **Multi-agent orchestration** (Planner, Navigator, Observer, Analyst) significantly improves reliability
4. **Session-aware state management** prevents context loss across navigations
5. **Steel.dev trade-off**: 50-100ms latency per action, but scalability and reliability worth it

---

## 1. Problem Statement & Scope

### The Problem

Traditional browser automation suffers from brittleness: CSS selectors break with UI updates, timing issues cause flaky tests, and the "maintenance tax" is unsustainable. Industry data indicates 50%+ of E2E test failures stem from automation fragility rather than actual bugs.

### What We're Building (MVP)

An **agentic browser AI system** capable of:

1. **Autonomous QA Testing**: Execute test scenarios described in natural language
2. **Multi-Step Workflows**: Handle 10-30 step sequences with form submissions, data extraction, and verification
3. **Self-Correction**: Automatically adapt to minor UI changes and recover from common failures
4. **Deep Observability**: Console errors, network monitoring, performance metrics (proven in Bugzer)
5. **Task Learning**: Record successful workflows for reuse

### MVP Scope

**In Scope:**
- Web applications accessible via Chrome (SPAs, server-rendered, hybrid)
- Standard authentication flows
- Data extraction and validation
- Real-time monitoring (console errors, network, performance)
- Workflow recording and replay
- Streaming execution via Vercel AI SDK format

**Out of Scope (Future Phases):**
- Cross-browser testing
- Visual regression detection
- Human-in-the-loop approval flows
- Lifecycle hooks architecture (future direction from Bugzer roadmap)

### Success Criteria (MVP)

| Metric | MVP Target |
|--------|-----------|
| Task Success Rate | 70% |
| Auto-Recovery Rate | 50% |
| Avg Task Latency (10 steps) | 90s |
| Max Workflow Length | 30 steps |
| Console Error Detection | 100% |

---

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              API Layer                                       │
│                    (FastAPI + WebSocket + Vercel AI SDK Streaming)           │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                      Multi-Agent Orchestration (LangGraph)                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │   Planner    │  │  Navigator   │  │   Observer   │  │   Analyst    │    │
│  │   Agent      │  │    Agent     │  │    Agent     │  │    Agent     │    │
│  │ (Decompose)  │  │  (Execute)   │  │  (Monitor)   │  │  (Report)    │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
│                              │                                               │
│                    ┌─────────┴─────────┐                                    │
│                    │    LangGraph      │                                    │
│                    │  State Machine    │                                    │
│                    └───────────────────┘                                    │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                      Browser Interaction Layer                               │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                   SessionAwareController (Custom)                     │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────────┐  │  │
│  │  │  Session   │  │   Memory   │  │    Goal    │  │    Action      │  │  │
│  │  │   State    │  │   Context  │  │   History  │  │    History     │  │  │
│  │  └────────────┘  └────────────┘  └────────────┘  └────────────────┘  │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────────────────┐  │
│  │  Steel.dev   │───▶│ browser-use  │───▶│    Custom Actions            │  │
│  │  (Sessions)  │    │   (Agent)    │    │  (Monitor, Extract, etc.)   │  │
│  └──────────────┘    └──────────────┘    └──────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    JavaScript Injection Layer (Real-Time)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │   Network    │  │   Console    │  │ Performance  │  │    Layout      │  │
│  │   Monitor    │  │   Capture    │  │   Metrics    │  │   Anomalies    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  └────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            Memory & Storage                                  │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌─────────────────────┐   │
│  │  Working   │  │  Session   │  │  Workflow  │  │   Execution Logs    │   │
│  │  Memory    │  │  Metrics   │  │  Library   │  │   (Screenshots)     │   │
│  │ (In-Prompt)│  │ (Supabase) │  │ (Postgres) │  │   (Cloudflare R2)   │   │
│  └────────────┘  └────────────┘  └────────────┘  └─────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Architecture Justification (Validated by Bugzer)

1. **Four-Agent Design over Tri-Agent**: Bugzer proved Observer agent is critical for real-time anomaly detection. Analyst agent generates actionable reports.

2. **Custom SessionAwareController**: Default browser-use controller lacks session persistence, memory management, and goal tracking. Custom controller is essential.

3. **JavaScript Injection over Playwright APIs**: Playwright APIs are one-shot; our JS runs continuously for real-time monitoring. This was a key Bugzer learning.

4. **Steel.dev Trade-off Accepted**: 50-100ms latency per action vs <10ms local, but we get scalability, reliability, and managed infrastructure.

---

## 3. Multi-Agent Architecture

### 3.1 Agent Roles (Evolved from Bugzer)

| Agent | Role | Model | Temperature |
|-------|------|-------|-------------|
| **Planner** | Task decomposition, goal management | Claude Sonnet 4.5 | 0.3 |
| **Navigator** | Browser action execution | Claude Sonnet 4.5 | 0.1 |
| **Observer** | Real-time monitoring, anomaly detection | Claude Sonnet 4.5 | 0.0 |
| **Analyst** | Report generation, pattern correlation | Claude Sonnet 4.5 | 0.2 |

### 3.2 Model Configuration

```python
from langchain_anthropic import ChatAnthropic

class AgentConfig:
    """Model configuration for each agent role."""
    
    PLANNER = {
        "model": "claude-sonnet-4-5",
        "temperature": 0.3,
        "max_tokens": 4096,
    }
    
    NAVIGATOR = {
        "model": "claude-sonnet-4-5", 
        "temperature": 0.1,  # Precision for actions
        "max_tokens": 2048,
    }
    
    OBSERVER = {
        "model": "claude-sonnet-4-5",
        "temperature": 0.0,  # Deterministic anomaly detection
        "max_tokens": 1024,
    }
    
    ANALYST = {
        "model": "claude-sonnet-4-5",
        "temperature": 0.2,
        "max_tokens": 4096,
    }
```

### 3.3 LangGraph State Machine

```python
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

class AgentState(TypedDict):
    # Task management
    task_id: str
    original_task: str
    plan: list[dict]
    current_step_index: int
    
    # Session context (from Bugzer SessionAwareController)
    session_id: str
    memory_context: dict
    goal_history: list[dict]
    action_history: list[dict]
    
    # Page state
    current_url: str
    current_screenshot: Optional[str]
    simplified_dom: str
    
    # Monitoring data (Bugzer's key innovation)
    network_requests: list[dict]
    network_errors: list[dict]
    console_errors: list[dict]
    performance_metrics: dict
    layout_anomalies: list[dict]
    
    # Control flow
    retry_count: int
    max_retries: int
    failure_reason: Optional[str]
    
    # Results
    extracted_data: dict
    anomalies_detected: list[dict]
    report: Optional[str]


def build_workflow() -> StateGraph:
    workflow = StateGraph(AgentState)
    
    # Add nodes for each agent
    workflow.add_node("plan", planner_node)
    workflow.add_node("navigate", navigator_node)
    workflow.add_node("observe", observer_node)
    workflow.add_node("analyze", analyst_node)
    workflow.add_node("reflect", reflection_node)
    workflow.add_node("finalize", finalize_node)
    
    # Entry point
    workflow.set_entry_point("plan")
    
    # Flow: Plan -> Navigate -> Observe -> (conditional)
    workflow.add_edge("plan", "navigate")
    workflow.add_edge("navigate", "observe")
    
    # After observation, decide next step
    workflow.add_conditional_edges(
        "observe",
        route_after_observation,
        {
            "continue": "navigate",      # More steps to execute
            "retry": "reflect",          # Step failed, reflect
            "analyze": "analyze",        # Task complete, generate report
            "fail": "finalize"           # Unrecoverable failure
        }
    )
    
    workflow.add_edge("reflect", "navigate")
    workflow.add_edge("analyze", "finalize")
    workflow.add_edge("finalize", END)
    
    return workflow


def route_after_observation(state: AgentState) -> str:
    """Route based on observation results."""
    # Check for critical anomalies
    if state.get("anomalies_detected"):
        critical = [a for a in state["anomalies_detected"] if a.get("severity") == "critical"]
        if critical:
            return "fail"
    
    # Check if current step succeeded
    if state.get("step_failed"):
        if state["retry_count"] < state["max_retries"]:
            return "retry"
        return "fail"
    
    # Check if more steps
    if state["current_step_index"] < len(state["plan"]):
        return "continue"
    
    # Task complete
    return "analyze"
```

---

## 4. Custom Controller (Core Innovation from Bugzer)

### 4.1 SessionAwareController

```python
from browser_use import Agent, Browser, BrowserContext, Controller
import json
import time

# Global session storage (in production: Supabase)
session_metrics_storage = {}

class SessionAwareController(Controller):
    """
    Extended controller with session persistence, memory management, 
    and goal tracking. This is the key differentiation from default browser-use.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.session_id = None
        self.memory_context = {}
        self.goal_history = []
        self.action_history = []
        self.current_step = 0
    
    def initialize_session(self, session_id: str):
        """Initialize or restore session state."""
        self.session_id = session_id
        
        if session_id not in session_metrics_storage:
            session_metrics_storage[session_id] = {
                "pages": {},
                "memory": {},
                "goals": [],
                "actions": [],
                "start_time": time.time()
            }
        else:
            # Restore state
            stored = session_metrics_storage[session_id]
            self.memory_context = stored.get("memory", {})
            self.goal_history = stored.get("goals", [])
            self.action_history = stored.get("actions", [])
    
    def _store_memory_update(self, memory_type: str, content: str):
        """Persist memory across navigations."""
        session_data = session_metrics_storage[self.session_id]
        if "memory" not in session_data:
            session_data["memory"] = {}
        
        session_data["memory"][memory_type] = {
            "content": content,
            "timestamp": time.time(),
            "step_number": self.current_step
        }
        self.memory_context = session_data["memory"]
    
    def _track_goal(self, goal: str, status: str):
        """Track goal completion for debugging."""
        goal_entry = {
            "goal": goal,
            "status": status,
            "timestamp": time.time(),
            "page_url": self.page.url if self.page else None,
            "step_number": self.current_step
        }
        self.goal_history.append(goal_entry)
        session_metrics_storage[self.session_id]["goals"].append(goal_entry)
    
    def _track_action(self, action_name: str, params: dict, result: str):
        """Track all actions for replay and debugging."""
        action_entry = {
            "action": action_name,
            "params": params,
            "result": result,
            "timestamp": time.time(),
            "step_number": self.current_step
        }
        self.action_history.append(action_entry)
        session_metrics_storage[self.session_id]["actions"].append(action_entry)

    # ===== Custom Actions (Registered with @self.action decorator) =====
    
    @Controller.action('Capture performance metrics')
    async def capture_performance_metrics(self) -> str:
        """Capture Web Vitals and performance timing."""
        perf_metrics = await self.page.evaluate("""() => {
            const perfData = window.performance.timing;
            const paintEntries = performance.getEntriesByType('paint');
            
            return {
                pageLoadTime: perfData.loadEventEnd - perfData.navigationStart,
                domContentLoaded: perfData.domContentLoadedEventEnd - perfData.navigationStart,
                firstContentfulPaint: paintEntries
                    .find(e => e.name === 'first-contentful-paint')?.startTime || 0,
                largestContentfulPaint: 0, // Would need PerformanceObserver
                timeToInteractive: perfData.domInteractive - perfData.navigationStart
            };
        }""")
        
        # Store in session
        page_url = self.page.url
        session_data = session_metrics_storage[self.session_id]
        if page_url not in session_data["pages"]:
            session_data["pages"][page_url] = {}
        session_data["pages"][page_url]["performance"] = perf_metrics
        
        self._track_action("capture_performance_metrics", {}, json.dumps(perf_metrics))
        return json.dumps(perf_metrics)
    
    @Controller.action('Detect page anomalies')
    async def detect_page_anomalies(self) -> str:
        """Detect console errors, layout issues, slow resources."""
        anomalies = await self.page.evaluate("""() => {
            const monitor = window.__BROWSER_USE_MONITOR || {
                consoleErrors: [],
                networkErrors: [],
                networkRequests: []
            };
            
            const issues = {
                consoleErrors: monitor.consoleErrors,
                networkErrors: monitor.networkErrors,
                layoutIssues: [],
                performanceIssues: []
            };
            
            // Detect off-screen elements (potential layout bugs)
            document.querySelectorAll('*').forEach(el => {
                const rect = el.getBoundingClientRect();
                if (rect.width > 0 && rect.height > 0) {
                    if (rect.top < -1000 || rect.left < -1000) {
                        issues.layoutIssues.push({
                            element: el.tagName,
                            issue: 'offscreen',
                            position: { top: rect.top, left: rect.left }
                        });
                    }
                }
            });
            
            // Detect slow resources
            performance.getEntriesByType('resource').forEach(resource => {
                if (resource.duration > 3000) {
                    issues.performanceIssues.push({
                        resource: resource.name,
                        duration: resource.duration,
                        type: resource.initiatorType
                    });
                }
            });
            
            return issues;
        }""")
        
        # Store anomalies
        page_url = self.page.url
        session_data = session_metrics_storage[self.session_id]
        if page_url not in session_data["pages"]:
            session_data["pages"][page_url] = {}
        session_data["pages"][page_url]["anomalies"] = anomalies
        
        self._track_action("detect_page_anomalies", {}, json.dumps(anomalies))
        return json.dumps(anomalies)
    
    @Controller.action('Get network summary')
    async def get_network_summary(self) -> str:
        """Get summary of all network requests and errors."""
        network_data = await self.page.evaluate("""() => {
            const monitor = window.__BROWSER_USE_MONITOR || {
                networkRequests: [],
                networkErrors: []
            };
            
            return {
                totalRequests: monitor.networkRequests.length,
                failedRequests: monitor.networkErrors.length,
                requests: monitor.networkRequests.slice(-20), // Last 20
                errors: monitor.networkErrors
            };
        }""")
        
        self._track_action("get_network_summary", {}, json.dumps(network_data))
        return json.dumps(network_data)
    
    @Controller.action('Store memory')
    async def store_memory(self, memory_type: str, content: str) -> str:
        """Store information in session memory for later retrieval."""
        self._store_memory_update(memory_type, content)
        return f"Stored {memory_type}: {content[:100]}..."
    
    @Controller.action('Recall memory')
    async def recall_memory(self, memory_type: str) -> str:
        """Retrieve information from session memory."""
        if memory_type in self.memory_context:
            return json.dumps(self.memory_context[memory_type])
        return f"No memory found for type: {memory_type}"
```

### 4.2 JavaScript Injection for Real-Time Monitoring

```python
async def inject_monitoring_scripts(page):
    """
    Inject monitoring scripts into page. This runs continuously,
    unlike Playwright APIs which are one-shot.
    """
    await page.evaluate("""() => {
        // Only inject once
        if (window.__BROWSER_USE_MONITOR) return;
        
        window.__BROWSER_USE_MONITOR = {
            networkRequests: [],
            networkErrors: [],
            consoleErrors: [],
            performanceMarks: [],
            startTime: Date.now()
        };
        
        // ===== Intercept XMLHttpRequest =====
        const originalXhrOpen = XMLHttpRequest.prototype.open;
        const originalXhrSend = XMLHttpRequest.prototype.send;
        
        XMLHttpRequest.prototype.open = function(method, url) {
            this._url = url;
            this._method = method;
            this._startTime = performance.now();
            return originalXhrOpen.apply(this, arguments);
        };
        
        XMLHttpRequest.prototype.send = function() {
            const xhr = this;
            
            xhr.addEventListener('load', function() {
                const duration = performance.now() - xhr._startTime;
                window.__BROWSER_USE_MONITOR.networkRequests.push({
                    method: xhr._method,
                    url: xhr._url,
                    status: xhr.status,
                    duration: duration,
                    timestamp: Date.now()
                });
            });
            
            xhr.addEventListener('error', function() {
                window.__BROWSER_USE_MONITOR.networkErrors.push({
                    method: xhr._method,
                    url: xhr._url,
                    error: 'XHR failed',
                    timestamp: Date.now()
                });
            });
            
            return originalXhrSend.apply(this, arguments);
        };
        
        // ===== Intercept Fetch =====
        const originalFetch = window.fetch;
        window.fetch = async function(...args) {
            const startTime = performance.now();
            const url = args[0]?.url || args[0];
            const method = args[1]?.method || 'GET';
            
            try {
                const response = await originalFetch.apply(this, args);
                const duration = performance.now() - startTime;
                
                window.__BROWSER_USE_MONITOR.networkRequests.push({
                    method: method,
                    url: url,
                    status: response.status,
                    duration: duration,
                    timestamp: Date.now()
                });
                
                return response;
            } catch (error) {
                window.__BROWSER_USE_MONITOR.networkErrors.push({
                    method: method,
                    url: url,
                    error: error.message,
                    timestamp: Date.now()
                });
                throw error;
            }
        };
        
        // ===== Capture Console Errors =====
        const originalConsoleError = console.error;
        console.error = function(...args) {
            window.__BROWSER_USE_MONITOR.consoleErrors.push({
                message: args.map(a => String(a)).join(' '),
                timestamp: Date.now(),
                type: 'console.error'
            });
            return originalConsoleError.apply(this, args);
        };
        
        // ===== Capture Unhandled Errors =====
        window.addEventListener('error', (event) => {
            window.__BROWSER_USE_MONITOR.consoleErrors.push({
                message: event.message,
                filename: event.filename,
                lineno: event.lineno,
                colno: event.colno,
                timestamp: Date.now(),
                type: 'window.error'
            });
        });
        
        // ===== Capture Unhandled Promise Rejections =====
        window.addEventListener('unhandledrejection', (event) => {
            window.__BROWSER_USE_MONITOR.consoleErrors.push({
                message: String(event.reason),
                timestamp: Date.now(),
                type: 'unhandledrejection'
            });
        });
        
        console.log('[BrowserUseMonitor] Monitoring initialized');
    }""")


async def setup_browser_monitoring_hooks(browser_context: BrowserContext):
    """
    Set up monitoring hooks for all pages in context.
    Re-injects on navigation and new pages.
    """
    playwright_context = browser_context.context
    
    async def _inject_for_page(page):
        await inject_monitoring_scripts(page)
        
        # Re-inject on navigation
        page.on("load", lambda _: asyncio.create_task(inject_monitoring_scripts(page)))
        
        # Log network failures at Playwright level too
        page.on("requestfailed", lambda request:
            logger.warning(f"Network failure: {request.url} - {request.failure}")
        )
    
    # Inject for existing pages
    for page in playwright_context.pages:
        await _inject_for_page(page)
    
    # Inject for new pages
    playwright_context.on("page", lambda page: asyncio.create_task(_inject_for_page(page)))
```

---

## 5. Browser Integration with Steel.dev

### 5.1 Session Management

```python
from steel import Steel
from browser_use import Agent, Browser, BrowserConfig

STEEL_API_KEY = os.getenv("STEEL_API_KEY")
STEEL_CONNECT_URL = "wss://connect.steel.dev"

class SteelSessionManager:
    def __init__(self):
        self.client = Steel(api_key=STEEL_API_KEY)
        self.active_sessions: dict[str, str] = {}
    
    async def create_session(self, task_id: str) -> str:
        """Create Steel session with optimal settings."""
        session = await self.client.sessions.create(
            options={
                "proxy": True,
                "solve_captcha": True,  # Steel handles CAPTCHAs
                "session_timeout": 1800,  # 30 min
                "viewport": {"width": 1920, "height": 1080}
            }
        )
        self.active_sessions[task_id] = session.id
        return session.id
    
    def get_cdp_url(self, session_id: str) -> str:
        """Get CDP URL for browser-use connection."""
        return f"{STEEL_CONNECT_URL}?apiKey={STEEL_API_KEY}&sessionId={session_id}"
    
    async def release_session(self, task_id: str):
        if task_id in self.active_sessions:
            await self.client.sessions.release(self.active_sessions[task_id])
            del self.active_sessions[task_id]


async def create_agent(
    task: str,
    session_id: str,
    controller: SessionAwareController,
    llm: ChatAnthropic
) -> Agent:
    """Create browser-use agent connected to Steel session."""
    
    session_manager = SteelSessionManager()
    cdp_url = session_manager.get_cdp_url(session_id)
    
    browser = Browser(
        BrowserConfig(
            cdp_url=cdp_url
        )
    )
    
    # Initialize controller with session
    controller.initialize_session(session_id)
    
    agent = Agent(
        llm=llm,
        task=task,
        controller=controller,
        browser=browser,
        use_vision=True  # Enable screenshot analysis
    )
    
    return agent
```

---

## 6. Agent Implementations

### 6.1 Observer Agent (Anomaly Detection)

```python
async def observer_node(state: AgentState) -> AgentState:
    """
    Observer agent monitors page state and detects anomalies.
    Runs after each navigation action.
    """
    controller = state["controller"]
    
    # Capture all monitoring data
    performance = await controller.capture_performance_metrics()
    anomalies = await controller.detect_page_anomalies()
    network = await controller.get_network_summary()
    
    performance_data = json.loads(performance)
    anomalies_data = json.loads(anomalies)
    network_data = json.loads(network)
    
    # Classify anomalies by severity
    detected_anomalies = []
    
    # Console errors are high severity
    for error in anomalies_data.get("consoleErrors", []):
        detected_anomalies.append({
            "type": "console_error",
            "severity": "high",
            "message": error.get("message"),
            "timestamp": error.get("timestamp")
        })
    
    # Network errors are high severity
    for error in network_data.get("errors", []):
        detected_anomalies.append({
            "type": "network_error",
            "severity": "high",
            "url": error.get("url"),
            "error": error.get("error")
        })
    
    # Slow page load is medium severity
    if performance_data.get("pageLoadTime", 0) > 5000:
        detected_anomalies.append({
            "type": "slow_page_load",
            "severity": "medium",
            "load_time_ms": performance_data["pageLoadTime"]
        })
    
    # Layout issues are medium severity
    for issue in anomalies_data.get("layoutIssues", []):
        detected_anomalies.append({
            "type": "layout_issue",
            "severity": "medium",
            "element": issue.get("element"),
            "issue": issue.get("issue")
        })
    
    return {
        **state,
        "network_requests": network_data.get("requests", []),
        "network_errors": network_data.get("errors", []),
        "console_errors": anomalies_data.get("consoleErrors", []),
        "performance_metrics": performance_data,
        "layout_anomalies": anomalies_data.get("layoutIssues", []),
        "anomalies_detected": detected_anomalies
    }
```

### 6.2 Analyst Agent (Report Generation)

```python
import numpy as np
from collections import defaultdict

async def analyst_node(state: AgentState) -> AgentState:
    """
    Analyst agent correlates data and generates actionable report.
    """
    session_id = state["session_id"]
    session_data = session_metrics_storage.get(session_id, {})
    
    # Calculate aggregate metrics
    pages_data = session_data.get("pages", {})
    
    # Average load time
    load_times = [
        page_data.get("performance", {}).get("pageLoadTime", 0)
        for page_data in pages_data.values()
        if page_data.get("performance")
    ]
    avg_load_time = np.mean(load_times) if load_times else 0
    
    # Error patterns
    error_patterns = defaultdict(int)
    for page_data in pages_data.values():
        for error in page_data.get("anomalies", {}).get("consoleErrors", []):
            # Extract error type from message
            error_msg = error.get("message", "")
            error_type = error_msg.split(":")[0] if ":" in error_msg else "Unknown"
            error_patterns[error_type] += 1
    
    # Slow resources
    slow_resources = []
    for page_url, page_data in pages_data.items():
        for issue in page_data.get("anomalies", {}).get("performanceIssues", []):
            slow_resources.append({
                "page": page_url,
                "resource": issue.get("resource"),
                "duration_ms": issue.get("duration")
            })
    
    # Generate recommendations
    recommendations = []
    
    if avg_load_time > 3000:
        recommendations.append({
            "severity": "high",
            "issue": "Slow page loads",
            "detail": f"Average load time: {avg_load_time:.0f}ms",
            "recommendation": "Consider lazy loading, code splitting, or CDN optimization"
        })
    
    if error_patterns:
        recommendations.append({
            "severity": "high",
            "issue": "JavaScript errors detected",
            "detail": f"Found {sum(error_patterns.values())} errors across {len(error_patterns)} types",
            "recommendation": "Review error patterns and fix underlying issues"
        })
    
    if slow_resources:
        recommendations.append({
            "severity": "medium",
            "issue": "Slow resources detected",
            "detail": f"Found {len(slow_resources)} resources taking >3s to load",
            "recommendation": "Optimize or lazy-load slow resources"
        })
    
    # Format report
    report = {
        "summary": {
            "pages_visited": len(pages_data),
            "total_actions": len(state.get("action_history", [])),
            "avg_load_time_ms": avg_load_time,
            "total_errors": sum(error_patterns.values()),
            "anomalies_detected": len(state.get("anomalies_detected", []))
        },
        "error_patterns": dict(error_patterns),
        "slow_resources": slow_resources[:10],  # Top 10
        "recommendations": recommendations,
        "goal_completion": {
            "total_goals": len(state.get("goal_history", [])),
            "completed": len([g for g in state.get("goal_history", []) if g["status"] == "completed"]),
            "failed": len([g for g in state.get("goal_history", []) if g["status"] == "failed"])
        }
    }
    
    return {
        **state,
        "report": report
    }
```

---

## 7. API with Vercel AI SDK Streaming

### 7.1 Streaming Format (from Bugzer)

```python
from fastapi import FastAPI, WebSocket
from fastapi.responses import StreamingResponse
import json
import asyncio
from typing import AsyncGenerator

app = FastAPI(title="QA Agent API")


async def stream_vercel_format(
    agent_stream: AsyncGenerator
) -> AsyncGenerator[str, None]:
    """
    Convert agent output to Vercel AI SDK streaming format.
    Format: {type}:{json_data}\n
    """
    async for chunk in agent_stream:
        # Text content
        if hasattr(chunk, "content") and chunk.content:
            yield f"0:{json.dumps(chunk.content)}\n"
        
        # Tool calls
        elif hasattr(chunk, "tool_calls") and chunk.tool_calls:
            for tool_call in chunk.tool_calls:
                yield f'9:{{"toolCallId":"{tool_call["id"]}","toolName":"{tool_call["name"]}"}}\n'
        
        # Custom events (anomalies, metrics)
        elif hasattr(chunk, "event_type"):
            if chunk.event_type == "anomaly":
                yield f'8:{json.dumps({"type": "anomaly", "data": chunk.data})}\n'
            elif chunk.event_type == "metrics":
                yield f'8:{json.dumps({"type": "metrics", "data": chunk.data})}\n'
        
        # Agent step completion
        elif hasattr(chunk, "step_complete"):
            yield f'8:{json.dumps({"type": "step", "step": chunk.step_number, "status": "complete"})}\n'


@app.post("/api/run")
async def run_task(request: TaskRequest):
    """Run QA task with streaming response."""
    
    async def generate():
        session_manager = SteelSessionManager()
        session_id = await session_manager.create_session(request.task_id)
        
        try:
            controller = SessionAwareController()
            llm = ChatAnthropic(model="claude-sonnet-4-5", temperature=0.1)
            
            agent = await create_agent(
                task=request.task,
                session_id=session_id,
                controller=controller,
                llm=llm
            )
            
            # Set up monitoring
            await setup_browser_monitoring_hooks(agent.browser_context)
            
            # Navigate to starting URL
            if request.url:
                await agent.browser.goto(request.url)
            
            # Run agent and stream results
            async for chunk in agent.run_stream():
                async for formatted in stream_vercel_format(iter([chunk])):
                    yield formatted
            
            # Generate final report
            state = await analyst_node(controller.get_state())
            yield f'8:{json.dumps({"type": "report", "data": state["report"]})}\n'
            
        finally:
            await session_manager.release_session(request.task_id)
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


@app.websocket("/api/ws/{task_id}")
async def websocket_task(websocket: WebSocket, task_id: str):
    """WebSocket endpoint for real-time task streaming."""
    await websocket.accept()
    
    session_manager = SteelSessionManager()
    session_id = await session_manager.create_session(task_id)
    
    try:
        controller = SessionAwareController()
        controller.initialize_session(session_id)
        
        # Send initial state
        await websocket.send_json({
            "type": "connected",
            "session_id": session_id
        })
        
        # Run agent
        llm = ChatAnthropic(model="claude-sonnet-4-5", temperature=0.1)
        agent = await create_agent(
            task="", # Will be set from first message
            session_id=session_id,
            controller=controller,
            llm=llm
        )
        
        # Wait for task
        task_msg = await websocket.receive_json()
        agent.task = task_msg["task"]
        
        if task_msg.get("url"):
            await agent.browser.goto(task_msg["url"])
        
        # Set up monitoring
        await setup_browser_monitoring_hooks(agent.browser_context)
        
        # Stream execution
        async for chunk in agent.run_stream():
            await websocket.send_json({
                "type": "chunk",
                "data": chunk
            })
        
        # Send final report
        state = await analyst_node(controller.get_state())
        await websocket.send_json({
            "type": "report",
            "data": state["report"]
        })
        
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })
    finally:
        await session_manager.release_session(task_id)
        await websocket.close()
```

---

## 8. Memory & Persistence

### 8.1 Supabase Schema (Production)

```sql
-- Sessions table
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id TEXT NOT NULL,
    steel_session_id TEXT NOT NULL,
    status TEXT DEFAULT 'active',
    created_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,
    
    -- Aggregated metrics
    total_actions INTEGER DEFAULT 0,
    total_errors INTEGER DEFAULT 0,
    pages_visited INTEGER DEFAULT 0,
    avg_load_time_ms FLOAT
);

-- Actions table (for replay)
CREATE TABLE actions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES sessions(id),
    action_name TEXT NOT NULL,
    action_params JSONB,
    result TEXT,
    step_number INTEGER,
    timestamp TIMESTAMP DEFAULT NOW()
);

-- Anomalies table
CREATE TABLE anomalies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES sessions(id),
    anomaly_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    page_url TEXT,
    details JSONB,
    timestamp TIMESTAMP DEFAULT NOW()
);

-- Workflows table (for reuse)
CREATE TABLE workflows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    description TEXT,
    domain TEXT NOT NULL,
    steps JSONB NOT NULL,
    execution_count INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    -- Embedding for similarity search
    embedding VECTOR(1536)
);

-- Indexes
CREATE INDEX idx_sessions_task ON sessions(task_id);
CREATE INDEX idx_actions_session ON actions(session_id);
CREATE INDEX idx_anomalies_session ON anomalies(session_id);
CREATE INDEX idx_anomalies_type ON anomalies(anomaly_type);
CREATE INDEX idx_workflows_domain ON workflows(domain);
```

### 8.2 Supabase Client

```python
from supabase import create_client, Client
import os

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


class SessionStorage:
    """Persist session data to Supabase."""
    
    async def create_session(self, task_id: str, steel_session_id: str) -> str:
        result = supabase.table("sessions").insert({
            "task_id": task_id,
            "steel_session_id": steel_session_id
        }).execute()
        return result.data[0]["id"]
    
    async def record_action(
        self,
        session_id: str,
        action_name: str,
        params: dict,
        result: str,
        step_number: int
    ):
        supabase.table("actions").insert({
            "session_id": session_id,
            "action_name": action_name,
            "action_params": params,
            "result": result,
            "step_number": step_number
        }).execute()
    
    async def record_anomaly(
        self,
        session_id: str,
        anomaly_type: str,
        severity: str,
        page_url: str,
        details: dict
    ):
        supabase.table("anomalies").insert({
            "session_id": session_id,
            "anomaly_type": anomaly_type,
            "severity": severity,
            "page_url": page_url,
            "details": details
        }).execute()
    
    async def complete_session(
        self,
        session_id: str,
        metrics: dict
    ):
        supabase.table("sessions").update({
            "status": "completed",
            "completed_at": "now()",
            "total_actions": metrics.get("total_actions", 0),
            "total_errors": metrics.get("total_errors", 0),
            "pages_visited": metrics.get("pages_visited", 0),
            "avg_load_time_ms": metrics.get("avg_load_time_ms")
        }).eq("id", session_id).execute()
```

---

## 9. Core Dependencies

```toml
# pyproject.toml
[project]
name = "qa-agent"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    # Core Agent (from Bugzer)
    "browser-use>=0.1.0",
    "langgraph>=0.1.0",
    "langchain-anthropic>=0.1.0",
    
    # Browser Infrastructure
    "steel-sdk>=0.1.0",
    "playwright>=1.40.0",
    
    # API
    "fastapi>=0.109.0",
    "uvicorn>=0.27.0",
    "websockets>=12.0",
    
    # Database
    "supabase>=2.0.0",
    
    # Utilities
    "pydantic>=2.5.0",
    "structlog>=24.0.0",
    "numpy>=1.26.0",
]
```

---

## 10. MVP Roadmap

### Phase 1: Core Infrastructure (Week 1)

**Goal:** Steel + browser-use integration with custom controller

**Deliverables:**
1. Steel.dev session management
2. SessionAwareController with memory/goal tracking
3. JavaScript injection for monitoring
4. Basic action execution

**Success Criteria:**
- Execute 5-step task with monitoring data captured
- Session persistence works

### Phase 2: Multi-Agent Orchestration (Week 2)

**Goal:** LangGraph state machine with all 4 agents

**Deliverables:**
1. LangGraph workflow with Planner, Navigator, Observer, Analyst
2. Observer agent anomaly detection
3. Analyst agent report generation
4. Basic self-correction loop

**Success Criteria:**
- 10-step tasks with 60% success rate
- Anomaly detection working

### Phase 3: API & Streaming (Week 3)

**Goal:** Production API with Vercel AI SDK streaming

**Deliverables:**
1. FastAPI with streaming endpoints
2. WebSocket support
3. Supabase persistence
4. End-to-end integration

**Success Criteria:**
- Full streaming working
- Data persisted to Supabase

### Phase 4: Polish & Workflows (Week 4)

**Goal:** Workflow learning and reuse

**Deliverables:**
1. Workflow recording from successful runs
2. Workflow matching and replay
3. Dashboard for monitoring
4. Documentation

**Success Criteria:**
- 70% success rate on known patterns
- Workflow reuse working

---

## 11. Key Learnings from Bugzer (Applied)

| Learning | Application in Plan |
|----------|---------------------|
| Custom Controller is essential | SessionAwareController with full implementation |
| JavaScript injection beats Playwright APIs | Complete injection system for network/console/performance |
| Multi-agent improves reliability | Four-agent design (Planner, Navigator, Observer, Analyst) |
| Session state management critical | Full session_metrics_storage with persistence |
| Steel.dev latency is acceptable trade-off | Architecture designed around Steel's strengths |
| Vercel AI SDK streaming works well | Complete streaming implementation included |

---

## 12. Future Direction: Lifecycle Hooks (from Bugzer Roadmap)

The current architecture couples monitoring logic with agent actions. Future iterations will implement declarative hooks:

```python
# Future API (not for MVP)
from bugzer.hooks import LifecycleHook, HookRegistry

class PerformanceHook(LifecycleHook):
    async def on_page_load(self, page, context):
        metrics = await page.evaluate("...")
        context.metrics[page.url] = metrics
    
    async def on_action_before(self, action_name, args, context):
        context.action_timestamps[action_name] = time.time()
    
    async def on_action_after(self, action_name, result, context):
        duration = time.time() - context.action_timestamps[action_name]
        context.action_durations.append((action_name, duration))

registry = HookRegistry()
registry.register(PerformanceHook())

agent = BugzerAgent(task="Test checkout", hooks=registry)
```

This enables:
- **Separation of Concerns**: Monitoring decoupled from agent logic
- **Reusability**: Hooks work across implementations
- **Composability**: Stack hooks without code changes
- **Framework-agnostic**: Support Playwright, Puppeteer, Selenium
