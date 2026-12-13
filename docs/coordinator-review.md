# Revisão coordenada — 12/12/2026

## Evidência executada

- `28` testes Python aprovados; saída em `coordinator-tests.txt`.
- Build TypeScript/Vite executado pela frente responsável; logs locais no diretório docs.
- Auditoria Python de dependências travadas: zero vulnerabilidades conhecidas encontradas no momento da consulta (`dependency-audit.json`).
- Bandit sobre backends: zero findings finais; gerador pseudoaleatório do mercado usado exclusivamente para dados sintéticos, com justificativa explícita.
- Varredura de padrões de segredos: nenhum valor correspondente encontrado na revisão coordenada. Isso não prova ausência absoluta de segredos.
- Licenças verificadas: código original MIT, fontes sintéticas declaradas, nenhum peso/modelo privado incluído.

## Operação no navegador

Login demonstrativo, execução do DAG starter, dois ramos concluídos, aprovação da síntese, conclusão e memória persistente. Editor de etapas inspecionado. Sessão renovada após reinício do servidor.

Verificação interativa realizada via browser automation no Chromium local. Não confundir com execução automatizada do suite Playwright: os resultados deste último ficam no GitHub Actions após publicação.

Após publicação, o [run 49058633802](https://github.com/viniciuscribeiro/ai-agent-orchestrator/actions/runs/49058633802) aprovou 28 testes Python e 2 execuções E2E Chromium (desktop e mobile), além de build e npm audit. Capturas completas foram inspecionadas e preservadas em `screenshots/desktop.png` e `screenshots/mobile.png`; metodologia e correções em `e2e.md`.

## Correções verificadas

Separação de reservas e consumo, validação de tokens não negativos e contratos de provider, aprovação assíncrona, suporte WebSocket real e recuperação interrupted ao reiniciar. Rodada posterior: regressões para desconexão de streams WebSocket ociosos e encerramento após status terminal; campos Objetivo/Provedor receberam nomes acessíveis explícitos. Os 28 testes foram reexecutados localmente após essas correções, e o smoke HTTP/WebSocket passou novamente.

## Limites da validação

Docker não disponível no ambiente; receita não executada. Nenhum serviço pago contratado. Modelos externos opcionais não foram carregados; mocks validam contratos, não precisão/inferência neural real. TestClient emite aviso de depreciação de httpx, sem falha de testes. Esta revisão é direcionada ao demonstrador local e não uma certificação de produção.

## Demonstração visual

`demo-trace.json` contém fatos extraídos de chamadas reais às APIs locais; `site/demo.gif` é a renderização offline desses fatos. Não representa captura do frontend nem backend hospedado. As interfaces também foram inspecionadas separadamente no navegador.
