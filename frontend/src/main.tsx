import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

import type { Agent, Node, Workflow, Run, Event, Memory } from "./types";
import { createApi, API_BASE } from "./api";
let token = sessionStorage.getItem("atlas-token") || "";
const api = createApi(() => token);
function App() {
  const [agents, setAgents] = useState<Agent[]>([]),
    [workflows, setWorkflows] = useState<Workflow[]>([]),
    [runs, setRuns] = useState<Run[]>([]),
    [events, setEvents] = useState<Event[]>([]),
    [memory, setMemory] = useState<Memory[]>([]);
  const [active, setActive] = useState(""),
    [workflow, setWorkflow] = useState("starter"),
    [page, setPage] = useState("workspace"),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(false),
    [connected, setConnected] = useState(false),
    [theme, setTheme] = useState(localStorage.getItem("atlas-theme") || "dark");
  const [task, setTask] = useState(
      "Elaborar um plano de avaliação de um assistente de IA para documentos corporativos.",
    ),
    [mode, setMode] = useState("demo"),
    [budget, setBudget] = useState(4096),
    [draft, setDraft] = useState<Node[]>([]),
    [wfName, setWfName] = useState("Meu workflow"),
    [agentName, setAgentName] = useState(""),
    [agentRole, setAgentRole] = useState(""),
    [agentPrompt, setAgentPrompt] = useState(""),
    [key, setKey] = useState("");
  const latest = useRef(active);
  latest.current = active;
  async function load() {
    const [a, w, r, m] = await Promise.all([
      api<Agent[]>("/agents"),
      api<Workflow[]>("/workflows"),
      api<Run[]>("/runs"),
      api<Memory[]>("/memory"),
    ]);
    setAgents(a);
    setWorkflows(w);
    setRuns(r);
    setMemory(m);
    setConnected(true);
  }
  async function action(fn: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    if (token) action(load);
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("atlas-theme", theme);
  }, [theme]);
  useEffect(() => {
    if (!connected) return;
    const timer = setInterval(() => {
      load().catch((e) => setError(e.message));
      if (latest.current)
        api<Event[]>("/runs/" + latest.current + "/events")
          .then(setEvents)
          .catch((e) => setError(e.message));
    }, 1200);
    return () => clearInterval(timer);
  }, [connected]);
  useEffect(() => {
    setEvents([]);
    if (!active) return;
    api<Event[]>("/runs/" + active + "/events")
      .then(setEvents)
      .catch((e) => setError(e.message));
    const ws = new WebSocket(
      `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}${API_BASE}/ws/runs/${active}`,
    );
    ws.onopen = () => ws.send(JSON.stringify({ token }));
    ws.onmessage = (e) =>
      setEvents((previous) => {
        const map = new Map(previous.map((x) => [x.id, x]));
        (JSON.parse(e.data) as Event[]).forEach((x) => map.set(x.id, x));
        return [...map.values()].sort((a, b) => a.id - b.id);
      });
    return () => ws.close();
  }, [active]);
  const current = workflows.find((w) => w.id === workflow),
    selected = runs.find((r) => r.id === active),
    pending = events.filter(
      (e) =>
        e.kind === "approval_required" &&
        !events.some(
          (a) => a.node_id === e.node_id && a.kind === "approval_resolved",
        ),
    );
  function addNode() {
    let index = 1;
    while (draft.some((n) => n.id === "step_" + index)) index++;
    setDraft([
      ...draft,
      {
        id: "step_" + index,
        agent_id: agents[0]?.id || "",
        depends_on: [],
        approval: false,
        tool: "none",
        timeout_seconds: 30,
        retries: 1,
      },
    ]);
  }
  function editNode(index: number, patch: Partial<Node>) {
    setDraft(
      draft.map((node, i) => (i === index ? { ...node, ...patch } : node)),
    );
  }
  async function start() {
    const result = await api<{ id: string }>("/runs", "POST", {
      workflow_id: workflow,
      task,
      mode,
      token_budget: budget,
    });
    setActive(result.id);
    setNotice("Execução criada. Acompanhe os eventos abaixo.");
    await load();
  }
  return (
    <div className="shell">
      <aside>
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            setPage("workspace");
          }}
        >
          <span className="brand-mark">◈</span> ATLAS
          <span className="brand-sub">AGENT OPERATIONS</span>
        </a>
        <p className="nav-caption">CONTROL PLANE</p>
        <nav>
          {[
            ["workspace", "◫", "Workspace"],
            ["builder", "⌘", "Workflow studio"],
            ["agents", "◎", "Agentes"],
            ["memory", "≋", "Memória persistente"],
          ].map(([id, icon, label]) => (
            <button
              key={id}
              className={page === id ? "nav active" : "nav"}
              onClick={() => setPage(id)}
            >
              <span>{icon}</span>
              {label}
            </button>
          ))}
        </nav>
        <div className="side-bottom">
          <span className="status-dot" /> Ambiente local
          <div>Projeto independente · AI assisted</div>
          <button
            className="subtle"
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          >
            {theme === "dark" ? "☀ Tema claro" : "☾ Tema escuro"}
          </button>
        </div>
      </aside>
      <main>
        <header>
          <span>
            Engineering portfolio <b>/</b> Orchestration
          </span>
          <span className="pill">
            {connected ? "API conectada" : "Conexão necessária"}
          </span>
        </header>
        <section className="heading">
          <div>
            <div className="eyebrow">MULTI-AGENT INTELLIGENCE</div>
            <h1>
              {page === "workspace"
                ? "Da intenção à execução."
                : page === "builder"
                  ? "Construa o próximo fluxo."
                  : page === "agents"
                    ? "Uma equipe, múltiplas lentes."
                    : "Conhecimento que permanece."}
            </h1>
            <p>
              Coordene especialistas. Inspecione cada etapa. Mantenha o
              controle.
            </p>
          </div>
          <div className="orbit">✳</div>
        </section>
        {!connected && (
          <section className="panel connect">
            <h2>Abra seu ambiente de operação</h2>
            <p>
              O modo de demonstração executa um DAG real com respostas
              determinísticas. Ollama exige modelo local configurado.
            </p>
            <button
              className="primary"
              disabled={busy}
              onClick={() =>
                action(async () => {
                  const s = await api<{ token: string }>("/auth/demo", "POST");
                  token = s.token;
                  sessionStorage.setItem("atlas-token", token);
                  await load();
                })
              }
            >
              Entrar na demonstração local →
            </button>
            <div className="inline">
              <input
                aria-label="Chave de API configurada"
                type="password"
                placeholder="Ou informe sua API key configurada"
                value={key}
                onChange={(e) => setKey(e.target.value)}
              />
              <button
                disabled={!key || busy}
                onClick={() =>
                  action(async () => {
                    token = key;
                    sessionStorage.setItem("atlas-token", token);
                    await load();
                  })
                }
              >
                Conectar
              </button>
            </div>
          </section>
        )}
        {error && (
          <div role="alert" className="alert error">
            {error}
            <button onClick={() => setError("")} aria-label="Fechar erro">
              ×
            </button>
          </div>
        )}
        {notice && (
          <div role="status" className="alert">
            {notice}
            <button onClick={() => setNotice("")} aria-label="Fechar mensagem">
              ×
            </button>
          </div>
        )}
        {connected && (
          <>
            <section className="metrics">
              <article>
                <span>AGENTES DISPONÍVEIS</span>
                <strong>{agents.length.toString().padStart(2, "0")}</strong>
                <small>Especialistas configuráveis</small>
              </article>
              <article>
                <span>EXECUÇÕES CONCLUÍDAS</span>
                <strong>
                  {runs
                    .filter((r) => r.status === "completed")
                    .length.toString()
                    .padStart(2, "0")}
                </strong>
                <small>Histórico persistente local</small>
              </article>
              <article>
                <span>TOKENS REGISTRADOS</span>
                <strong>
                  {runs.reduce((sum, r) => sum + r.tokens, 0).toLocaleString()}
                </strong>
                <small>Estimados em modo demo</small>
              </article>
              <article>
                <span>AGUARDANDO APROVAÇÃO</span>
                <strong>{pending.length.toString().padStart(2, "0")}</strong>
                <small>Você decide a próxima etapa</small>
              </article>
            </section>
            {page === "workspace" && (
              <>
                <div className="workspace-grid">
                  <section className="panel">
                    <div className="section-title">
                      <h2>Mission brief</h2>
                      <span className="tiny">01 / CONFIGURAR</span>
                    </div>
                    <label>
                      Objetivo
                      <textarea
                        aria-label="Objetivo"
                        value={task}
                        onChange={(e) => setTask(e.target.value)}
                        maxLength={8000}
                      />
                    </label>
                    <div className="two">
                      <label>
                        Workflow
                        <select
                          value={workflow}
                          onChange={(e) => setWorkflow(e.target.value)}
                        >
                          {workflows.map((w) => (
                            <option key={w.id} value={w.id}>
                              {w.name}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label>
                        Provedor
                        <select
                          aria-label="Provedor"
                          value={mode}
                          onChange={(e) => setMode(e.target.value)}
                        >
                          <option value="demo">
                            Demo determinística · sem LLM
                          </option>
                          <option value="ollama">Ollama · modelo local</option>
                        </select>
                      </label>
                    </div>
                    <label>
                      Orçamento de tokens (estimado)
                      <input
                        type="number"
                        min={128}
                        max={32000}
                        value={budget}
                        onChange={(e) => setBudget(+e.target.value)}
                      />
                    </label>
                    <p className="footnote">
                      O limite interrompe novas etapas; contagens do provedor
                      podem exceder a estimativa. Nenhuma ferramenta executa
                      shell ou ações externas.
                    </p>
                    <button
                      className="primary wide"
                      disabled={busy || task.length < 3}
                      onClick={() => action(start)}
                    >
                      {busy ? "Preparando…" : "Iniciar execução ↗"}
                    </button>
                  </section>
                  <section className="panel graph-panel">
                    <div className="section-title">
                      <h2>Execution graph</h2>
                      <span className="tiny">DAG / LIVE</span>
                    </div>
                    <div className="graph">
                      {current?.nodes.map((node, i) => (
                        <React.Fragment key={node.id}>
                          {i > 0 && (
                            <div className="connector">
                              {node.depends_on.length
                                ? "↓ depende de " + node.depends_on.join(", ")
                                : "∥ ramo paralelo"}
                            </div>
                          )}
                          <div
                            className={
                              "node " +
                              (events.some(
                                (e) =>
                                  e.node_id === node.id &&
                                  e.kind === "completed",
                              )
                                ? "done"
                                : "")
                            }
                          >
                            <span className="node-icon">
                              {node.approval ? "◇" : "◎"}
                            </span>
                            <div>
                              <b>
                                {
                                  agents.find((a) => a.id === node.agent_id)
                                    ?.name
                                }
                              </b>
                              <small>
                                {node.id} ·{" "}
                                {node.approval
                                  ? "aprovação humana"
                                  : "execução automática"}
                              </small>
                            </div>
                            <span className="node-state">
                              {events.some(
                                (e) =>
                                  e.node_id === node.id &&
                                  e.kind === "completed",
                              )
                                ? "✓"
                                : "○"}
                            </span>
                          </div>
                        </React.Fragment>
                      ))}
                    </div>
                    <div className="legend">
                      <span>● Independentes executam em paralelo</span>
                      <span>◇ Human-in-the-loop</span>
                    </div>
                  </section>
                </div>
                <div className="workspace-grid lower">
                  <section className="panel">
                    <div className="section-title">
                      <h2>Execution history</h2>
                      <span className="tiny">ÚLTIMAS 100</span>
                    </div>
                    {!runs.length && (
                      <p className="empty">Sua primeira missão começa acima.</p>
                    )}
                    <div className="run-list">
                      {runs.map((run) => (
                        <button
                          key={run.id}
                          className={
                            "run " + (active === run.id ? "selected" : "")
                          }
                          onClick={() => setActive(run.id)}
                        >
                          <div>
                            <b>{run.task}</b>
                            <small>
                              {new Date(run.created).toLocaleString("pt-BR")} ·{" "}
                              {run.mode}
                            </small>
                          </div>
                          <span className={"badge " + run.status}>
                            {run.status}
                          </span>
                        </button>
                      ))}
                    </div>
                  </section>
                  <section className="panel">
                    <div className="section-title">
                      <h2>Live trace</h2>
                      {selected && (
                        <span className="tiny">{selected.id.slice(0, 8)}</span>
                      )}
                    </div>
                    {selected &&
                      ["running", "queued"].includes(selected.status) && (
                        <button
                          className="danger"
                          onClick={() =>
                            action(async () => {
                              await api("/runs/" + active + "/cancel", "POST");
                              await load();
                            })
                          }
                        >
                          Cancelar execução
                        </button>
                      )}
                    {pending.map((e) => (
                      <div className="approval" key={e.id}>
                        <b>Aprovação solicitada · {e.node_id}</b>
                        <p>Autoriza continuar esta etapa local?</p>
                        <div className="inline">
                          <button
                            className="primary"
                            onClick={() =>
                              action(async () => {
                                await api(
                                  "/runs/" + active + "/approve/" + e.node_id,
                                  "POST",
                                  { approved: true },
                                );
                                setEvents(
                                  await api<Event[]>(
                                    "/runs/" + active + "/events",
                                  ),
                                );
                              })
                            }
                          >
                            Aprovar
                          </button>
                          <button
                            onClick={() =>
                              action(async () => {
                                await api(
                                  "/runs/" + active + "/approve/" + e.node_id,
                                  "POST",
                                  { approved: false },
                                );
                                setEvents(
                                  await api<Event[]>(
                                    "/runs/" + active + "/events",
                                  ),
                                );
                              })
                            }
                          >
                            Recusar
                          </button>
                        </div>
                      </div>
                    ))}
                    <div className="trace">
                      {!events.length && (
                        <p className="empty">
                          Selecione ou inicie uma execução para inspecionar os
                          eventos.
                        </p>
                      )}
                      {events.map((e) => (
                        <details
                          key={e.id}
                          className="event"
                          open={e.kind === "completed"}
                        >
                          <summary>
                            <span className="trace-dot" />
                            {e.node_id || "coordinator"} <b>{e.kind}</b>
                            <time>
                              {new Date(e.created).toLocaleTimeString()}
                            </time>
                          </summary>
                          <pre>
                            {typeof e.payload.output === "string"
                              ? e.payload.output
                              : JSON.stringify(e.payload, null, 2)}
                          </pre>
                        </details>
                      ))}
                    </div>
                  </section>
                </div>
              </>
            )}
            {page === "builder" && (
              <section className="panel">
                <div className="section-title">
                  <h2>Visual workflow editor</h2>
                  <button onClick={addNode}>+ Adicionar etapa</button>
                </div>
                <label>
                  Nome do workflow
                  <input
                    value={wfName}
                    onChange={(e) => setWfName(e.target.value)}
                    maxLength={100}
                  />
                </label>
                <p className="footnote">
                  Adicione etapas e conecte dependências. Sem dependências, os
                  agentes executam em paralelo. Ciclos são rejeitados pela API.
                </p>
                <div className="builder-grid">
                  {draft.map((node, i) => (
                    <article className="builder-node" key={node.id}>
                      <div className="section-title">
                        <b>{node.id}</b>
                        <button
                          aria-label={"Remover " + node.id}
                          onClick={() =>
                            setDraft(
                              draft
                                .filter((_, index) => index !== i)
                                .map((n) => ({
                                  ...n,
                                  depends_on: n.depends_on.filter(
                                    (d) => d !== node.id,
                                  ),
                                })),
                            )
                          }
                        >
                          ×
                        </button>
                      </div>
                      <label>
                        Agente
                        <select
                          value={node.agent_id}
                          onChange={(e) =>
                            editNode(i, { agent_id: e.target.value })
                          }
                        >
                          {agents.map((a) => (
                            <option key={a.id} value={a.id}>
                              {a.name}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label>
                        Dependências
                        <select
                          multiple
                          value={node.depends_on}
                          onChange={(e) =>
                            editNode(i, {
                              depends_on: Array.from(
                                e.target.selectedOptions,
                                (x) => x.value,
                              ),
                            })
                          }
                        >
                          {draft
                            .filter((n) => n.id !== node.id)
                            .map((n) => (
                              <option key={n.id}>{n.id}</option>
                            ))}
                        </select>
                      </label>
                      <label className="check">
                        <input
                          type="checkbox"
                          checked={node.approval}
                          onChange={(e) =>
                            editNode(i, { approval: e.target.checked })
                          }
                        />{" "}
                        Exigir aprovação humana
                      </label>
                      <label>
                        Ferramenta
                        <select
                          value={node.tool}
                          onChange={(e) =>
                            editNode(i, { tool: e.target.value })
                          }
                        >
                          <option value="none">Nenhuma</option>
                          <option value="word_count">
                            Contador de palavras local
                          </option>
                        </select>
                      </label>
                      <div className="two">
                        <label>
                          Timeout (s)
                          <input
                            type="number"
                            min={1}
                            max={120}
                            value={node.timeout_seconds}
                            onChange={(e) =>
                              editNode(i, { timeout_seconds: +e.target.value })
                            }
                          />
                        </label>
                        <label>
                          Retries
                          <input
                            type="number"
                            min={0}
                            max={3}
                            value={node.retries}
                            onChange={(e) =>
                              editNode(i, { retries: +e.target.value })
                            }
                          />
                        </label>
                      </div>
                    </article>
                  ))}
                </div>
                {!draft.length && (
                  <div className="empty">
                    Seu canvas está vazio. Adicione a primeira etapa.
                  </div>
                )}
                <button
                  className="primary"
                  disabled={!draft.length || busy || !wfName.trim()}
                  onClick={() =>
                    action(async () => {
                      const result = await api<Workflow>("/workflows", "POST", {
                        name: wfName,
                        nodes: draft,
                      });
                      await load();
                      setWorkflow(result.id);
                      setPage("workspace");
                      setNotice("Workflow salvo e selecionado.");
                    })
                  }
                >
                  Salvar workflow →
                </button>
              </section>
            )}
            {page === "agents" && (
              <div className="workspace-grid">
                <section className="panel">
                  <h2>Agent registry</h2>
                  {agents.map((a) => (
                    <article className="agent-card" key={a.id}>
                      <div className="avatar">{a.name[0]}</div>
                      <div>
                        <h3>{a.name}</h3>
                        <span className="tiny">{a.role}</span>
                        <p>{a.prompt}</p>
                      </div>
                    </article>
                  ))}
                </section>
                <form
                  className="panel"
                  onSubmit={(e) => {
                    e.preventDefault();
                    action(async () => {
                      await api("/agents", "POST", {
                        name: agentName,
                        role: agentRole,
                        prompt: agentPrompt,
                      });
                      setAgentName("");
                      setAgentRole("");
                      setAgentPrompt("");
                      await load();
                      setNotice("Agente criado.");
                    });
                  }}
                >
                  <h2>Configurar especialista</h2>
                  <label>
                    Nome
                    <input
                      required
                      maxLength={80}
                      value={agentName}
                      onChange={(e) => setAgentName(e.target.value)}
                    />
                  </label>
                  <label>
                    Especialidade
                    <input
                      required
                      maxLength={100}
                      value={agentRole}
                      onChange={(e) => setAgentRole(e.target.value)}
                    />
                  </label>
                  <label>
                    Instruções do sistema
                    <textarea
                      required
                      maxLength={4000}
                      value={agentPrompt}
                      onChange={(e) => setAgentPrompt(e.target.value)}
                    />
                  </label>
                  <button className="primary" disabled={busy}>
                    Criar agente
                  </button>
                </form>
              </div>
            )}
            {page === "memory" && (
              <section className="panel">
                <div className="section-title">
                  <h2>Persistent memory</h2>
                  <span className="tiny">SQLITE / ÚLTIMOS 100 REGISTROS</span>
                </div>
                <p className="footnote">
                  Saídas persistidas de etapas concluídas. Contexto de execução
                  usa as dependências do DAG; memória histórica é consultável e
                  não é injetada automaticamente em novas missões.
                </p>
                {memory.length ? (
                  memory.map((m) => (
                    <article className="memory" key={m.id}>
                      <b>
                        {agents.find((a) => a.id === m.agent_id)?.name ||
                          m.agent_id}
                      </b>
                      <time>{new Date(m.created).toLocaleString()}</time>
                      <pre>{m.content}</pre>
                    </article>
                  ))
                ) : (
                  <p className="empty">
                    Sem memórias. Execute uma missão para persistir as saídas.
                  </p>
                )}
              </section>
            )}
          </>
        )}
        <footer>
          ATLAS / AI Agent Orchestrator{" "}
          <span>v0.1.0 · Local engineering demonstrator</span>
        </footer>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
