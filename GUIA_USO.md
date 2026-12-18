# Guia de Uso - Artemis Test Automation Pipeline (ARTEMIS)

Pipeline completo: **Linguagem Natural → TestSpec → Código (6 frameworks) → Execução ARTEMIS → Dashboard**

**Frameworks Suportados:**
| Target | Frameworks |
|--------|------------|
| Mobile | Appium Python, Espresso Kotlin, Pytest-BDD, Robot Framework |
| **Web** | **Playwright Python** |
| **API** | **REST Assured Java**, **Playwright Python** |

---

## 📝 Changelog Recente (v2.0.0 - 2026-12-15)

### ✨ Novidades
- **Renomeação do projeto**: Pasta `mobile/` → `artemis-test-automation/` (reflete suporte a Mobile + Web + API)
- **Título da Interface Web**: "NL-to-Test Pipeline" → **"Artemis Test Automation Pipeline"**
- **String interna unificada**: `"Artemis-Test-Automation-Pipeline"` em todos os arquivos
- **Suporte Web no TestSpec**: Adicionado `DevicePlatform.WEB`, campos `browser` (chromium/firefox/webkit) e `headless` no `DeviceConfig`
- **Sistema de Handoff**: Documentação para transferência de contexto entre sessões (pasta `handoff/`)

### 🔧 Correções
- Atualizados 13+ arquivos com novo título e string interna
- Corrigido `test_spec.py`: enum `DevicePlatform` + campos web no `DeviceConfig`
- Corrigido `run_pipeline.py`: docstring e prints atualizados
- Atualizado `web_app/main.py`, `web_app/static/index.html`, `dashboard.py`, `test_executor.py`

### 📁 Estrutura Atualizada
```
artemis-test-automation/           ← NOVA RAIZ
├── artemis/                       ← Projeto ARTEMIS SDK
│   ├── web_app/                   ← Interface Web (FastAPI + Tailwind)
│   ├── artemis/sdk/               ← SDK Python
│   └── ...                        ← Demais módulos
├── handoff/                       ← Sistema de handoff entre sessões
├── CHANGELOG.md                   ← Histórico completo de mudanças
└── ...                            ← Arquivos de configuração
```

📖 **Ver histórico completo:** [`CHANGELOG.md`](../CHANGELOG.md)

---

## 📋 Pré-requisitos

| Requisito | Versão | Verificação |
|-----------|--------|-------------|
| Python | 3.11+ | `python --version` |
| Android SDK / ADB | Latest | `adb version` |
| Emulator ou Device físico | Android 10+ | `adb devices` |
| ARTEMIS MCP Server | Configurado | Ver abaixo |

### Configuração do ARTEMIS

```bash
# 1. Instalar ARTEMIS (se não instalado)
pip install artemis-sdk

# 2. Configurar credenciais (LLM para ARTEMIS)
# Editar ~/.env ou variáveis de ambiente:
# ANTHROPIC_API_KEY=sk-ant-...
# OU
# GOOGLE_API_KEY=...

# 3. Verificar devices conectados
adb devices
# Deve mostrar algo como:
# List of devices attached
# emulator-5554    device
```

---

## 🚀 Execução Rápida (Pipeline Completo)

### 1. Preparar o Cenário de Teste

Edite o arquivo `run_pipeline.py` e altere a variável `GHERKIN_SCENARIO`:

```python
# Em run_pipeline.py, linha ~35
GHERKIN_SCENARIO = """
Funcionalidade: Login no BankingApp
  Como um usuário do banco
  Eu quero fazer login com credenciais válidas
  Para acessar minha conta

  Cenário: Login com credenciais válidas
    Dado que o app BankingApp está aberto
    Quando eu preencho o campo "usuário" com "joao.silva"
    E eu preencho o campo "senha" com "MinhaSenh@123"
    E eu toco no botão "Entrar"
    Então devo ser direcionado para a "Home" da área logada com o saldo "R$ 12.345,67"
"""
```

**Suporta:** Português, Inglês, Gherkin (Given/When/Then ou Dado/Quando/Então)

### 2. Executar o Pipeline

```bash
cd H:\Projetos\fcc-claude\artemis-test-automation\artemis
python run_pipeline.py
```

### 3. Saída Esperada

```
======================================================================
ARTEMIS-TEST-AUTOMATION-PIPELINE - Execucao Completa
======================================================================

[1/5] Parseando linguagem natural -> TestSpec...
  TestSpec criado: abc12345
     Nome: Login BankingApp - Credenciais Validas
     Passos: 4

[2/5] Gerando codigo de teste (múltiplos frameworks)...
  Codigo Appium Python gerado: pipeline_output\generated_code\test_abc12345_appium.py
  Codigo Robot Framework gerado: pipeline_output\generated_code\test_abc12345_robot.robot
  Codigo Espresso Kotlin gerado: pipeline_output\generated_code\test_abc12345_espresso.kt
  Codigo Pytest-BDD (Gherkin) gerado: pipeline_output\generated_code\test_abc12345_bdd.feature

[3/5] Executando teste via ARTEMIS...
     Dispositivo: emulator-5554
  Execucao concluida!
     Status: PASSED
     Duracao: 1250ms
     Passos: 4/4 passaram
     Taxa sucesso: 100.0%
  Relatorio HTML: pipeline_output\test_results\abc12345\report.html

[4/5] Gerando dashboard web...
  Dashboard gerado: pipeline_output\dashboard\index.html

[5/5] Resumo da Pipeline
Teste: Login BankingApp - Credenciais Validas
Status Final: PASSED
```

---

## 📁 Estrutura de Arquivos Gerados

```
pipeline_output/
├── reports/                    # TestSpecs (JSON)
│   └── abc12345_spec.json
├── generated_code/             # Código de teste (4 frameworks)
│   ├── test_abc12345_appium.py      # Appium Python
│   ├── test_abc12345_robot.robot    # Robot Framework
│   ├── test_abc12345_espresso.kt    # Espresso Kotlin
│   └── test_abc12345_bdd.feature    # Pytest-BDD (Gherkin)
├── test_results/               # Resultados de execução
│   └── abc12345/
│       ├── report.html         # Relatório visual
│       └── report.json         # Dados para dashboard
└── dashboard/                  # Dashboard web
    └── index.html              # Abra no navegador
```

---

## 🔧 Executando Frameworks Individualmente

### Appium Python
```bash
# Instalar dependências
pip install appium-python-client selenium

# Executar
cd pipeline_output/generated_code
python test_abc12345_appium.py
```

### Robot Framework
```bash
# Instalar
pip install robotframework robotframework-appiumlibrary

# Executar
robot test_abc12345_robot.robot
```

### Espresso (Kotlin/Android)
```bash
# Copiar para projeto Android Studio
# app/src/androidTest/java/com/example/test_abc12345_espresso.kt
# Executar via: ./gradlew connectedAndroidTest
```

### Pytest-BDD (Gherkin)
```bash
# Instalar
pip install pytest-bdd pytest-appium

# Executar
pytest test_abc12345_bdd.feature -v
```

---

## 📊 Visualizando o Dashboard

### Opção 1: Abrir Diretamente no Navegador
```bash
# Windows
start pipeline_output\dashboard\index.html

# Linux/Mac
open pipeline_output/dashboard/index.html
# ou
xdg-open pipeline_output/dashboard/index.html
```

### Opção 2: Via file:// URL
Copie e cole no navegador:
```
file:///H:/Projetos/fcc-claude/mobile/artemis/pipeline_output/dashboard/index.html
```

### Opção 3: Servidor Local (Recomendado para evitar CORS)
```bash
cd pipeline_output/dashboard
python -m http.server 8080
# Abra: http://localhost:8080
```

---

## 📈 O que o Dashboard Mostra

| Seção | Descrição |
|-------|-----------|
| **Estatísticas Gerais** | Total execuções, passaram, falharam, taxa sucesso, duração média, total passos |
| **Tendência (30 dias)** | Gráfico de linha: taxa de sucesso por dia |
| **Duração Média** | Gráfico de barras: tempo médio por dia |
| **Detalhamento por Teste** | Tabela: cada teste, execuções, taxa sucesso, duração média |
| **Execuções Recentes** | Últimas 20 execuções com link "Ver Relatório" |

### Funcionalidades do Dashboard
- ✅ **Auto-refresh** - Botão "Atualizar" recarrega dados
- ✅ **Links para relatórios** - Clique em "Ver Relatório" abre o HTML detalhado
- ✅ **Responsivo** - Funciona em mobile/desktop
- ✅ **Tema claro/escuro** - Adapta ao sistema

---

## 📝 Entendendo o Relatório HTML

O relatório individual (`test_results/abc12345/report.html`) contém:

1. **Cabeçalho** - Nome do teste, ID, dispositivo, timestamps
2. **Resumo** - Cards: Total, Passaram, Falharam, Taxa, Duração
3. **Tabela de Passos** - Cada passo com:
   - ID do passo
   - Descrição
   - Ação (tap, input_text, assert, etc.)
   - Status (PASS/FAIL)
   - Duração
   - Assertions (passou/falhou)
   - Erro (se houver)
4. **Screenshots** - Capturadas automaticamente em falhas

---

## ➕ Como Adicionar Novos Cenários

Existem **3 formas** de adicionar novos cenários ao pipeline:

### Método 1: Via Interface Web (Recomendado - Mais Fácil)

1. Inicie o servidor web:
   ```bash
   cd H:\Projetos\fcc-claude\artemis-test-automation\artemis\web_app
   python -m uvicorn main:app --host 0.0.0.0 --port 8000
   ```

2. Abra no navegador: **http://localhost:8000**

3. Clique na aba **"Cenários"** → botão **"Novo Cenário"**

4. Preencha o formulário:
   - **Nome**: Ex: "Login BankingApp - Credenciais Válidas"
   - **Descrição**: (opcional) Descrição do que testa
   - **Target**: `mobile` / `web` / `api`
   - **Framework**: `appium` / `robot` / `espresso` / `pytest-bdd` / `playwright` / `rest`
   - **Idioma**: `pt-BR` ou `en-US`
   - **Cenário (Gherkin)**: Cole seu cenário Gherkin

5. Clique em **"Salvar Cenário"**

6. Para executar: vá na aba **"Execução"**, selecione o cenário, escolha o device e clique em **"Iniciar Execução"**

---

### Método 2: Via Código Python (Programático)

```python
import json
import uuid
from datetime import datetime
from pathlib import Path

SCENARIOS_DIR = Path("pipeline_output/scenarios")
SCENARIOS_DIR.mkdir(parents=True, exist_ok=True)

def criar_cenario(nome, gherkin, target="mobile", framework="appium", language="pt-BR", descricao=""):
    scenario = {
        "id": str(uuid.uuid4())[:8],
        "name": nome,
        "description": descricao,
        "gherkin": gherkin,
        "target": target,
        "framework": framework,
        "language": language,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "last_run": None,
        "last_status": None
    }
    
    file_path = SCENARIOS_DIR / f"{scenario['id']}.json"
    file_path.write_text(json.dumps(scenario, indent=2, ensure_ascii=False), encoding="utf-8")
    
    print(f"Cenário criado: {scenario['id']}")
    print(f"Arquivo: {file_path}")
    return scenario

# Exemplo de uso:
meu_gherkin = '''
Funcionalidade: Transferência PIX
  Como um usuário do banco
  Eu quero fazer uma transferência PIX
  Para enviar dinheiro instantaneamente

  Cenário: PIX para contato salvo
    Dado que estou na tela "PIX"
    Quando eu toco em "Contatos"
    E eu toco em "João Silva"
    E eu preencho "valor" com "100,00"
    E eu toco em "Confirmar"
    Então devo ver "Transferência realizada com sucesso"
'''

criar_cenario(
    nome="PIX - Transferência para Contato Salvo",
    gherkin=meu_gherkin,
    target="mobile",
    framework="appium",
    language="pt-BR",
    descricao="Testa fluxo completo de PIX para contato existente"
)
```

---

### Método 3: Editando `run_pipeline.py` (Para Execução Direta)

Edite o arquivo `run_pipeline.py` e altere a variável `GHERKIN_SCENARIO`:

```python
# Em run_pipeline.py, linha ~35
GHERKIN_SCENARIO = """
Funcionalidade: Sua Funcionalidade
  Como um tipo de usuário
  Eu quero uma ação
  Para obter um resultado

  Cenário: Nome do seu cenário
    Dado que pré-condição
    Quando ação principal
    E outra ação
    Então resultado esperado
"""
```

Depois execute:
```bash
python run_pipeline.py
```

---

### ✅ Dicas para Cenários que Funcionam

| Dica | Exemplo Ruim | Exemplo Bom |
|------|-------------|-------------|
| **Seja específico nos localizadores** | `Quando eu toco no botão` | `Quando eu toco no botão "Entrar"` |
| **Use aspas para textos** | `preenche campo usuario` | `preenche o campo "usuário"` |
| **Uma ação por passo** | `toca em entrar e preenche senha` | `Quando eu toco em "Entrar"\nE eu preencho "senha" com "123"` |
| **Use termos suportados** | `clica`, `digita`, `espera` | `toca`, `preenche`, `espera` |
| **Assertions claras** | `deve funcionar` | `Então devo ver "Bem-vindo"` |

### 🔧 Frameworks Suportados por Target

| Target | Frameworks Disponíveis (valores para Web UI / API) |
|--------|-----------------------------------------------------|
| `mobile` | `appium_python`, `robot_framework`, `espresso_kotlin`, `pytest_bdd` |
| `web` | `playwright_python` |
| `api` | `rest_assured_java`, `playwright_python` |

> **Nota:** Ao criar via Web UI, o framework padrão é sugerido baseado no target, mas você pode escolher qualquer combinação válida.

---

## 🎯 Personalizando a Execução

### Alterar Device/Emulator
```python
# Em run_pipeline.py
DEVICE_SERIAL = "emulator-5554"  # Ou serial do device físico
# Para auto-seleção: DEVICE_SERIAL = None
```

### Alterar Diretórios de Saída
```python
# Em run_pipeline.py
BASE_DIR = Path("meu_output_personalizado")
CODE_DIR = BASE_DIR / "codigo"
RESULTS_DIR = BASE_DIR / "resultados"
DASHBOARD_DIR = BASE_DIR / "dashboard"
REPORTS_DIR = BASE_DIR / "specs"
```

### Configurar Dashboard
```python
dashboard_config = DashboardConfig(
    title="Meu Projeto - Test Results",
    results_dir=RESULTS_DIR,
    output_dir=DASHBOARD_DIR,
    trend_days=30,           # Dias de histórico no gráfico
    max_runs_displayed=50,   # Máx. execuções na tabela
    auto_refresh_seconds=30, # Auto-refresh (opcional)
)
```

---

## 🐛 Troubleshooting

### Erro: "No device found"
```bash
# Verificar devices
adb devices

# Se emulator não aparece:
emulator -avd android-test -no-snapshot-load &
# Aguardar boot (1-3 min)
adb wait-for-device
```

### Erro: "ARTEMIS MCP not available"
```bash
# Verificar se MCP server está rodando
# No Claude Code: verificar configuração MCP
# Ou executar diagnóstico:
python -c "from artemis import diagnose; diagnose()"
```

### Erro: "ModuleNotFoundError: langchain_core"
```bash
# O pipeline usa lazy imports para evitar isso
# Se persistir:
pip install langchain-core
```

### Dashboard não carrega relatórios (file://)
- Use **Opção 3** (servidor local python -m http.server)
- Ou abra o relatório HTML diretamente: `test_results/abc12345/report.html`

### Emoji/Unicode no console Windows
```bash
# O pipeline já usa ASCII, mas se houver problemas:
chcp 65001  # UTF-8 no cmd
# Ou use PowerShell
```

---

## 📚 Exemplos de Cenários Suportados

### Login Simples
```gherkin
Cenário: Login válido
  Dado que o app está aberto
  Quando eu preencho "email" com "user@test.com"
  E eu preencho "senha" com "123456"
  E eu toco em "Entrar"
  Então devo ver "Bem-vindo"
```

### Navegação e Validação
```gherkin
Cenário: Ver saldo
  Dado que estou logado
  Quando eu toco no menu "Contas"
  E eu toco em "Conta Corrente"
  Então devo ver o saldo "R$ 1.234,56"
```

### Fluxo com Scroll/Swipe
```gherkin
Cenário: Lista de transações
  Dado que estou na tela "Extrato"
  Quando eu faço scroll para baixo
  Então devo ver "Transação PIX"
  E eu faço swipe à esquerda em "Transação PIX"
  Então devo ver botão "Detalhes"
```

### Asserções Diversas
```gherkin
Cenário: Validações
  Então o elemento "saldo" deve existir
  E o elemento "saldo" deve conter "R$"
  E o elemento "botao_sair" deve estar visível
  E o elemento "loading" não deve estar visível
  E deve aparecer toast "Login realizado"
```

### Testes de API (Playwright / REST Assured)
```gherkin
Cenário: Login via API
  Dado que a API está disponível
  Quando eu faço POST para "/auth/login" com body {"email": "user@test.com", "password": "123456"} e headers {"Content-Type": "application/json"}
  Então o status code deve ser 200
  E o body da resposta deve conter "token"
  E o JSON path "data.token" deve ser igual a "abc123"

Cenário: Buscar perfil do usuário
  Dado que tenho token de autenticação
  Quando eu faço GET para "/user/profile" com header "Authorization" = "Bearer token123"
  Então o status code deve ser 200
  E o JSON path "email" deve ser igual a "user@test.com"
  E o header "Content-Type" deve ser igual a "application/json"
```

### Testes Web (Playwright)
```gherkin
Cenário: Navegação web
  Dado que eu navego para "https://example.com"
  Quando eu clico no botão "Login"
  E eu preencho o campo "email" com "user@test.com"
  E eu preencho o campo "senha" com "123456"
  E eu clico no botão "Entrar"
  Então a URL deve conter "dashboard"
  E o título da página deve ser "Dashboard"
  E o elemento "welcome-message" deve conter "Bem-vindo"
```

---

## 🔄 Pipeline Programático (Python)

```python
import asyncio
from pathlib import Path
from artemis.sdk.parsers.nl_parser import NLParser
from artemis.sdk.generators.test_code_generator import TestCodeGenerator, TargetFramework
from artemis.sdk.executors.test_executor import TestExecutor
from artemis.sdk.dashboard.dashboard import TestDashboard, DashboardConfig

async def meu_pipeline(gherkin_text: str, device_serial: str = None, target: str = "mobile"):
    # 1. Parse
    parser = NLParser()
    parse_result = parser.parse(gherkin_text)
    test_spec = parse_result.test_spec
    
    # 2. Gerar código (frameworks baseados no target)
    if target == "mobile":
        frameworks = [
            TargetFramework.APPIUM_PYTHON,
            TargetFramework.ROBOT_FRAMEWORK,
            TargetFramework.ESPRESSO_KOTLIN,
            TargetFramework.PYTEST_BDD,
        ]
    elif target == "web":
        frameworks = [
            TargetFramework.PLAYWRIGHT_PYTHON,
        ]
    elif target == "api":
        frameworks = [
            TargetFramework.REST_ASSURED_JAVA,
            TargetFramework.PLAYWRIGHT_PYTHON,
        ]
    else:
        frameworks = [
            TargetFramework.APPIUM_PYTHON,
            TargetFramework.ROBOT_FRAMEWORK,
            TargetFramework.ESPRESSO_KOTLIN,
            TargetFramework.PYTEST_BDD,
            TargetFramework.PLAYWRIGHT_PYTHON,
            TargetFramework.REST_ASSURED_JAVA,
        ]
    
    codes = {}
    for fw in frameworks:
        code = TestCodeGenerator.generate(test_spec, fw)
        codes[fw] = code
        print(f"Gerado {fw.value}: {len(code)} chars")
    
    # 3. Executar
    executor = TestExecutor(test_spec, device_serial=device_serial)
    result = await executor.execute()
    print(f"Status: {result.status.value}")
    
    # 4. Dashboard
    dashboard = TestDashboard(DashboardConfig(
        results_dir=Path("resultados"),
        output_dir=Path("dashboard"),
    ))
    dashboard.load_results()
    dashboard.save_dashboard()
    
    return result, codes

# Uso
result, codes = asyncio.run(meu_pipeline(MINHA_GHERKIN))
```

---

## 📖 Referência Rápida de Ações Suportadas

### Ações Mobile
| Ação (PT) | Ação (EN) | Tipo | Parâmetros |
|-----------|-----------|------|------------|
| tocar / clicar | tap / click | TAP | locator |
| pressionar longo | long_press | LONG_PRESS | locator, duration |
| deslizar | swipe | SWIPE | direction, distance |
| rolar | scroll | SCROLL | direction |
| digitar | input_text | INPUT_TEXT | locator, text |
| limpar texto | clear_text | CLEAR_TEXT | locator |
| tecla | press_key | PRESS_KEY | keycode |
| abrir app | launch_app | LAUNCH_APP | package, activity |
| fechar app | close_app | CLOSE_APP | package |
| esperar | wait | WAIT | timeout |
| validar/assert | assert | ASSERT | locator, assertion_type |
| screenshot | take_screenshot | TAKE_SCREENSHOT | name |
| voltar | back | BACK | - |
| home | home | HOME | - |
| recentes | recents | RECENTS | - |
| rotacionar | rotate | ROTATE | orientation |
| notificações | open_notifications | OPEN_NOTIFICATIONS | - |
| config rápidas | open_quick_settings | OPEN_QUICK_SETTINGS | - |

### Ações Web (Playwright)
| Ação (PT) | Ação (EN) | Tipo | Parâmetros |
|-----------|-----------|------|------------|
| navegar | navigate | NAVIGATE | url |
| recarregar | reload | RELOAD | - |
| voltar navegador | go_back | GO_BACK | - |
| avançar navegador | go_forward | GO_FORWARD | - |
| hover | hover | HOVER | locator |
| selecionar dropdown | select | SELECT | locator, value |
| marcar checkbox | check | CHECK | locator |
| desmarcar checkbox | uncheck | UNCHECK | locator |
| duplo clique | double_click | DOUBLE_CLICK | locator |
| clique direito | right_click | RIGHT_CLICK | locator |

### Ações API (Playwright / REST Assured)
| Ação (PT) | Ação (EN) | Tipo | Parâmetros |
|-----------|-----------|------|------------|
| GET | http_get | HTTP_GET | endpoint, headers, query_params |
| POST | http_post | HTTP_POST | endpoint, body, headers, query_params |
| PUT | http_put | HTTP_PUT | endpoint, body, headers, query_params |
| PATCH | http_patch | HTTP_PATCH | endpoint, body, headers, query_params |
| DELETE | http_delete | HTTP_DELETE | endpoint, headers, query_params |
| definir header | set_header | SET_HEADER | headers dict |
| definir query param | set_query_param | SET_QUERY_PARAM | query_params dict |
| definir auth | set_auth | SET_AUTH | auth_type, token, username, password |

### Estratégias de Localizador
| Estratégia | Descrição | Exemplo |
|------------|-----------|---------|
| resource_id | ID do recurso Android | `com.app:id/btn_login` |
| text | Texto visível | `"Entrar"` |
| content_desc | Content description | `"Botão entrar"` |
| class_name | Classe do widget | `android.widget.Button` |
| xpath | XPath completo | `//Button[@text='Entrar']` |
| ocr | Texto via OCR | `"Saldo: R$ 100"` |
| image_template | Template de imagem | `templates/btn_login.png` |
| coordinates | Coordenadas absolutas | `500,800` |
| ai_description | Descrição em linguagem natural | `"botão azul de login no canto inferior"` |

### Tipos de Assertion

#### Mobile / Elementos
| Tipo | Descrição |
|------|-----------|
| element_exists | Elemento existe |
| element_not_exists | Elemento não existe |
| element_visible | Elemento visível |
| element_not_visible | Elemento não visível |
| element_enabled | Elemento habilitado |
| element_disabled | Elemento desabilitado |
| element_text_equals | Texto igual a |
| element_text_contains | Texto contém |
| element_text_matches | Texto corresponde a regex |
| element_checked | Checkbox marcado |
| element_not_checked | Checkbox não marcado |
| element_focused | Elemento focado |
| element_selected | Elemento selecionado |
| element_has_attribute | Elemento tem atributo |
| toast_shown | Toast apareceu |
| toast_not_shown | Toast não apareceu |
| activity_launched | Activity lançada |
| app_in_foreground | App em foreground |
| app_not_in_foreground | App não em foreground |
| screen_matches | Tela corresponde a template |

#### Web (Playwright)
| Tipo | Descrição |
|------|-----------|
| page_url_equals | URL da página igual a |
| page_url_contains | URL da página contém |
| page_title_equals | Título da página igual a |
| element_has_attribute | Elemento tem atributo |

#### API (Playwright / REST Assured)
| Tipo | Descrição |
|------|-----------|
| status_code_equals | Status code igual a |
| status_code_in_range | Status code em faixa (min/max) |
| response_body_equals | Body da resposta igual a |
| response_body_contains | Body da resposta contém |
| json_path_equals | JSON path igual a valor |
| json_path_exists | JSON path existe |
| json_path_not_exists | JSON path não existe |
| header_exists | Header existe |
| header_equals | Header igual a valor |
| response_time_less_than | Tempo de resposta menor que (ms) |
| content_type_equals | Content-Type igual a |

---

## ✅ Checklist de Validação

Antes de reportar bug, verifique:

- [ ] `adb devices` mostra device/emulator como `device`
- [ ] Emulator está totalmente bootado (launcher visível)
- [ ] Variáveis de ambiente LLM configuradas (ANTHROPIC_API_KEY ou GOOGLE_API_KEY)
- [ ] Python 3.11+ instalado
- [ ] ARTEMIS MCP server rodando (ver logs do Claude Code)
- [ ] Cenário Gherkin tem sintaxe válida (Dado/Quando/Então ou Given/When/Then)
- [ ] App alvo instalado no device (`adb shell pm list packages | grep banking`)

---

## 📞 Suporte

- **Issues**: Abra issue no repositório
- **Logs ARTEMIS**: Verificar `~/.artemis/logs/`
- **Debug pipeline**: Adicionar `print()` em `run_pipeline.py` para trace

---

*Pipeline Artemis-Test-Automation ARTEMIS - Automação mobile/web/API do natural language ao dashboard* 🚀