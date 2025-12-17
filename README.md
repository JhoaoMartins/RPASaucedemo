## Robô de compras — SauceDemo (Teste Técnico RPA)

Este projeto implementa um robô em **Python 3.x** usando **Selenium WebDriver** para automatizar o fluxo de compras no site `https://www.saucedemo.com/`.

Fluxo automatizado:

- **Login** com usuário de teste (`standard_user` / `secret_sauce`).
- **Leitura de produtos** a partir de um arquivo CSV (`produtos_compra.csv`) com pelo menos 3 itens.
- **Adição ao carrinho** de cada produto listado.
- **Validação no carrinho** dos produtos incluídos.
- **Checkout** com preenchimento dos dados de envio (fictícios).
- **Finalização do pedido** e captura da mensagem de sucesso.
- **Geração de log** em CSV com status por produto e timestamp.
- **Captura de screenshot** da tela de confirmação.

---

### Estrutura de arquivos

- `main.py` — Script principal do robô.
- `produtos_compra.csv` — Arquivo de entrada com os produtos.
- `requirements.txt` — Dependências Python do projeto.
- `relatorio_compras.csv` — **Saída** de log gerada pelo robô (criada na primeira execução).
- `screenshots/` — Diretório onde são salvas as imagens de evidência (criado automaticamente).

---

### Arquivo de entrada (`produtos_compra.csv`)

Formato esperado: CSV com cabeçalho **`Produto`** e valores exatamente como aparecem no site.

Exemplo:

```csv
Produto
Sauce Labs Backpack
Sauce Labs Bike Light
Sauce Labs Bolt T-Shirt
```

---

### Instalação

1. **Criar e ativar ambiente virtual (opcional, recomendado)**

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Linux/macOS (bash):

```bash
python -m venv .venv
source .venv/bin/activate
```

2. **Instalar dependências**

```bash
pip install -r requirements.txt
```

---

### Driver do navegador (Chrome)

O projeto utiliza **webdriver-manager** para fazer o download e gerenciar automaticamente o ChromeDriver compatível com a versão instalada do Chrome.

Você não precisa baixar o driver manualmente: ele será obtido na primeira execução.

Requisitos:

- Navegador **Google Chrome** instalado.
- A máquina deve ter acesso à internet na primeira execução (para baixar o driver).

---

### Execução do robô

Com o ambiente ativado e as dependências instaladas, execute:

```bash
python main.py --input produtos_compra.csv --headless false
```

Parâmetros disponíveis:

- `--input` / `-i`: Caminho para o CSV de entrada com a coluna `Produto`.
  - Padrão: `produtos_compra.csv`
- `--headless`: Executa o navegador em modo headless (`true` / `false`).
  - Padrão: `false`
- `--screenshot-dir`: Diretório para salvar as capturas de tela.
  - Padrão: `screenshots`
- `--log-output`: Caminho do arquivo de log CSV de saída.
  - Padrão: `relatorio_compras.csv`

Exemplos:

```bash
python main.py
python main.py --input produtos_compra.csv --headless true
python main.py --input produtos_compra.csv --headless true --log-output logs/relatorio_compras.csv
```

---

### Saída / Evidências

- **Log de compras** (`relatorio_compras.csv`):
  - Colunas:
    - `produto`
    - `status` (`sucesso` ou `erro`)
    - `motivo_erro` (preenchido em caso de falha)
    - `timestamp` (ISO 8601)
- **Screenshot**:
  - Pelo menos uma imagem é salva ao final do fluxo de checkout/confirmação, com nome:
    - `confirmacao_YYYYMMDD_HHMMSS.png`
  - Salva no diretório configurado (`screenshots` por padrão).

---

### Decisões técnicas

- **Selenium + webdriver-manager**:
  - Facilita o gerenciamento automático do ChromeDriver, evitando incompatibilidades de versão.
- **CSV nativo (módulo `csv`)**:
  - Utilizado o módulo `csv` nativo do Python para leitura do arquivo de entrada (`produtos_compra.csv`).
  - Decisão tomada para evitar dependências pesadas como `pandas`, simplificando a instalação e reduzindo o tamanho do ambiente.
  - A leitura é feita com `csv.DictReader`, que é eficiente e suficiente para o formato CSV simples utilizado.
- **Esperas explícitas (WebDriverWait)**:
  - Todas as interações críticas usam `WebDriverWait` + `expected_conditions` para evitar `time.sleep`.
  - Garante que o código aguarde apenas o tempo necessário para os elementos aparecerem, tornando a automação mais robusta e eficiente.
- **Tratamento de exceções**:
  - Caso algum produto falhe (não encontrado, timeout, erro de Selenium), o erro é registrado no log e o fluxo continua com os demais produtos.
- **Modo headless**:
  - Configurável via parâmetro `--headless true` para uso em ambientes sem interface gráfica ou em execução agendada/CI.



