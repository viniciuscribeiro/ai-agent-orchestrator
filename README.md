# ATLAS — AI Agent Orchestrator

![ATLAS](docs/portfolio-banner.svg)

[English](README.en.md) · [Arquitetura](docs/architecture.md) · [Evidências](docs/validation.md) · [Benchmark executado](docs/benchmark.json)

Uma plataforma local para configurar especialistas, desenhar dependências e acompanhar a execução de workflows de agentes com aprovação humana. Projeto independente de engenharia de Vinícius Cordeiro Ribeiro, desenvolvido com assistência de IA. Não representa clientes, usuários ou resultados comerciais.

## O que funciona

- Cadastro de agentes com nome, especialidade e instruções.
- Editor visual de etapas e dependências; validação de DAG, identificadores únicos e agentes existentes.
- Execução concorrente de ramos independentes e sequencial de dependências, com coordenador na síntese.
- Aprovação/recusa humana, cancelamento, retries limitados, timeout por etapa e histórico de falhas.
- Eventos persistidos e transmitidos por WebSocket, com polling de recuperação na interface.
- Memória persistente consultável; saídas de dependências fornecidas como contexto durante a execução.
- Histórico, registro de consumo, reserva de orçamento estimado e bloqueio de novas etapas ao ultrapassar o limite.
- Ferramenta local de contagem de palavras e integração real com a API de chat do Ollama.
- Interface responsiva ATLAS, temas claro/escuro, feedback, estados vazios e erros.

O modo **demo** executa o motor real com respostas determinísticas e uma espera simulada de 120 ms por nó. Não é inferência de LLM. O modo **Ollama** envia requisições reais ao modelo configurado; não é silenciosamente substituído pela demo quando indisponível.

## Executar localmente

Requisitos: Python 3.12 e Node.js 24+ compatível com Vite 8. Testado nesta entrega com Python 3.12.10 e Node 26.13.1, no Windows. Nenhuma credencial de API paga é necessária.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
cd frontend
npm ci
npm run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8101
```

Abra **http://127.0.0.1:8101** e selecione **Entrar na demonstração local**. Em Linux/macOS, use `python3 -m venv .venv` e `.venv/bin/python` no lugar do executável Windows. A API serve o frontend compilado na mesma origem. Documentação interativa em **http://127.0.0.1:8101/docs**.

Para desenvolvimento de frontend, mantenha a API ativa e execute `npm run dev` em `frontend/`; Vite usa a porta **5101** e encaminha `/api` para a API. Banco local criado automaticamente em `data/orchestrator.sqlite3`, ignorado pelo Git.

```sh
docker compose up --build
```

O Compose publica somente no loopback 127.0.0.1. Arquivos Docker fornecidos, **não executados neste ambiente**, onde Docker não está instalado.

### Exemplo de uso

1. Abra o workflow inicial `Research & review`.
2. Informe o objetivo e inicie a execução em modo demo.
3. Veja Vega e Sentinel iniciarem antes de qualquer um concluir.
4. Aprove a etapa `synthesis`; inspecione a saída de Atlas e a memória persistida.
5. No Workflow studio, adicione etapas, escolha agentes e dependências, salve e execute seu próprio fluxo.

### Modelo local real

Instale Ollama separadamente, escolha um modelo cuja licença permita seu uso e baixe-o por sua própria instalação. Configure as variáveis antes de iniciar a API:

```powershell
$env:OLLAMA_BASE_URL = 'http://127.0.0.1:11434'
$env:OLLAMA_MODEL = 'llama3.2'
```

O endereço é configurado exclusivamente no servidor. `.env.example` documenta as opções; o servidor **não carrega `.env` automaticamente**. Modelos e pesos não fazem parte deste repositório. A integração foi testada por contrato com respostas controladas; inferência real de Ollama não foi executada nesta entrega.

## Segurança e limites

Este é um workspace local compartilhado, não um serviço multi-tenant. O endpoint de demo concede acesso ao workspace quando `DEMO_MODE=true`. Para restringir o ambiente local, configure uma `API_KEY` aleatória e `DEMO_MODE=false`; a interface aceita a chave sem incorporá-la ao build. Não exponha o modo demo à internet.

As APIs exigem bearer token, os hosts são restritos (`ALLOWED_HOSTS`), o corpo HTTP é limitado a 1 MB e logs estruturados evitam conteúdo e credenciais. WebSocket verifica a origem e autentica na primeira mensagem, sem tokens em URLs. Nenhum código gerado é executado; ferramentas são uma allowlist local.

O orçamento é um **soft limit de tokens**, não um teto financeiro: entradas, contexto e uso real podem exceder a reserva. No modo demo, tokens são estimados por caracteres/4; Ollama usa contagens reportadas e validadas. Requisições que falham sem reportar uso não permitem contabilização exata. Sem preços, billing ou medição monetária.

Ao reiniciar, execuções incompletas viram `interrupted`; os eventos permanecem, mas a retomada automática do ponto exato não existe. Sessões demo são voláteis. A execução é de processo único e não tem fila distribuída, Redis, PostgreSQL, LangGraph ou workers duráveis. A memória histórica não é injetada automaticamente em novas tarefas. O editor usa cartões e seleção explícita de dependências, sem arrastar e soltar. Não há integração de ferramentas externas arbitrárias, SSO, RBAC ou observabilidade exportada via OpenTelemetry. Estas são limitações explícitas, não funcionalidades demonstradas.

## Testar e reproduzir resultados

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe benchmark.py
# Requer servidor local ativo em 8101:
.\.venv\Scripts\python.exe smoke_live.py
cd frontend
npm run build
npm audit
```

Evidências em `docs/test-results.txt`, `docs/benchmark.json` e `docs/live-smoke.json`. O benchmark mede o motor demo com SQLite e TestClient, não qualidade do modelo ou throughput de produção. Os números dependem da máquina e da concorrência com outros processos. Consulte o JSON bruto e a metodologia antes de compará-los.

## Stack e decisões

Python, FastAPI, Pydantic, SQLite/WAL, asyncio, HTTPX, WebSocket, React, TypeScript e Vite. SQLite reduz o custo de reprodução local; APIs e engine estão separados para viabilizar migração posterior. A migração inicial versionada é idempotente em `backend/storage.py`. GitHub Actions executa testes e build; o site estático é uma apresentação técnica, não um backend hospedado.

## Licenciamento e créditos

Código e dados sintéticos: MIT, conforme [LICENSE](LICENSE). Dependências mantêm suas próprias licenças; pins completos em `requirements.lock` e `frontend/package-lock.json`. Fontes opcionais do Google Fonts (DM Sans e Space Grotesk, SIL Open Font License) são carregadas por CSS, com fallback local. Nenhum peso de modelo, documento privado ou dado de cliente é distribuído.

Referências técnicas: [FastAPI](https://fastapi.tiangolo.com/tutorial/), [Vite](https://vite.dev/guide/), [Ollama chat API](https://docs.ollama.com/api/chat).


## Demonstração visual / Visual demonstration

![Recorded local API results, rendered offline](docs/site/demo.gif)

Visualização offline de chamadas reais à API local, não captura de tela nem backend público. / Offline rendering of recorded local API calls, not a frontend screenshot or hosted backend. See [coordinator review](docs/coordinator-review.md).
