import argparse
import csv
import os
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


SAUCE_URL = "https://www.saucedemo.com/"
SAUCE_USER = "standard_user"
SAUCE_PASSWORD = "secret_sauce"


@dataclass
class ProductResult:
    produto: str
    status: str
    motivo_erro: str
    timestamp: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Robô de compra automática no SauceDemo."
    )
    parser.add_argument(
        "--input",
        "-i",
        default="produtos_compra.csv",
        help="Caminho para o arquivo CSV de entrada com a coluna 'Produto'.",
    )
    parser.add_argument(
        "--headless",
        default="false",
        choices=["true", "false"],
        help="Executa o navegador em modo headless (true/false).",
    )
    parser.add_argument(
        "--screenshot-dir",
        default="screenshots",
        help="Diretório onde as capturas de tela serão salvas.",
    )
    parser.add_argument(
        "--log-output",
        default="relatorio_compras.csv",
        help="Arquivo CSV de saída com o log das compras.",
    )
    return parser.parse_args()


def create_driver(headless: bool) -> webdriver.Chrome:
    chrome_options = Options()
    if headless:
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    driver.maximize_window()
    return driver


def read_products(input_path: str) -> List[str]:
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {input_path}")

    # Leitura simples usando csv nativo; espera uma coluna chamada 'Produto'
    # Usa vírgula como delimitador padrão (formato CSV padrão)
    with open(input_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        raise ValueError("O arquivo está vazio ou não contém dados válidos.")

    if "Produto" not in rows[0]:
        raise ValueError("O arquivo de entrada deve conter uma coluna chamada 'Produto'.")

    produtos = [str(row["Produto"]).strip() for row in rows if row.get("Produto") and str(row["Produto"]).strip()]
    if not produtos:
        raise ValueError("Nenhum produto encontrado na coluna 'Produto'.")

    return produtos


def wait_for_element(
    driver: webdriver.Chrome, by: By, locator: str, timeout: int = 10
):
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((by, locator))
    )


def login(driver: webdriver.Chrome) -> None:
    driver.get(SAUCE_URL)

    username_input = wait_for_element(driver, By.ID, "user-name")
    password_input = wait_for_element(driver, By.ID, "password")
    login_button = wait_for_element(driver, By.ID, "login-button")

    username_input.clear()
    username_input.send_keys(SAUCE_USER)
    password_input.clear()
    password_input.send_keys(SAUCE_PASSWORD)
    login_button.click()

    # Valida que logou verificando a presença do inventário
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "inventory_container"))
    )


def add_product_to_cart(
    driver: webdriver.Chrome, product_name: str
) -> Optional[ProductResult]:
    timestamp = datetime.now().isoformat()
    try:
        # Localiza o card do produto pelo nome
        inventory_items = driver.find_elements(By.CLASS_NAME, "inventory_item")
        target_item = None
        for item in inventory_items:
            title_el = item.find_element(By.CLASS_NAME, "inventory_item_name")
            if title_el.text.strip() == product_name:
                target_item = item
                break

        if not target_item:
            return ProductResult(
                produto=product_name,
                status="erro",
                motivo_erro="Produto não encontrado na lista.",
                timestamp=timestamp,
            )

        # Clica no botão de adicionar ao carrinho
        add_button = target_item.find_element(By.TAG_NAME, "button")
        add_button.click()

        # Valida pelo badge do carrinho que há ao menos 1 item
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "shopping_cart_badge"))
        )

        return ProductResult(
            produto=product_name,
            status="sucesso",
            motivo_erro="",
            timestamp=timestamp,
        )
    except (NoSuchElementException, TimeoutException, WebDriverException) as e:
        return ProductResult(
            produto=product_name,
            status="erro",
            motivo_erro=str(e),
            timestamp=timestamp,
        )


def go_to_cart_and_validate_products(
    driver: webdriver.Chrome, expected_products: List[str]
) -> None:
    # Abre o carrinho
    cart_link = wait_for_element(driver, By.CLASS_NAME, "shopping_cart_link")
    cart_link.click()

    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "cart_contents_container"))
    )

    cart_items = driver.find_elements(By.CLASS_NAME, "cart_item")
    cart_product_names = []
    for item in cart_items:
        name_el = item.find_element(By.CLASS_NAME, "inventory_item_name")
        cart_product_names.append(name_el.text.strip())

    missing = [p for p in expected_products if p not in cart_product_names]
    if missing:
        raise AssertionError(
            f"Produtos faltando no carrinho: {', '.join(missing)}. Encontrados: {cart_product_names}"
        )


def checkout_and_finish(driver: webdriver.Chrome, screenshot_dir: str) -> str:
    # Botão Checkout
    checkout_button = wait_for_element(driver, By.ID, "checkout")
    checkout_button.click()

    # Preenche dados fictícios
    first_name = wait_for_element(driver, By.ID, "first-name")
    last_name = wait_for_element(driver, By.ID, "last-name")
    postal_code = wait_for_element(driver, By.ID, "postal-code")

    first_name.send_keys("Teste")
    last_name.send_keys("RPA")
    postal_code.send_keys("12345-000")

    continue_button = wait_for_element(driver, By.ID, "continue")
    continue_button.click()

    # Tela de overview
    wait_for_element(driver, By.ID, "checkout_summary_container")

    finish_button = wait_for_element(driver, By.ID, "finish")
    finish_button.click()

    # Captura mensagem de confirmação
    complete_header = wait_for_element(driver, By.CLASS_NAME, "complete-header")
    success_message = complete_header.text.strip()

    # Garante diretório de screenshots
    os.makedirs(screenshot_dir, exist_ok=True)
    screenshot_path = os.path.join(
        screenshot_dir,
        f"confirmacao_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png",
    )
    driver.save_screenshot(screenshot_path)

    return success_message


def write_log(results: List[ProductResult], output_path: str) -> None:
    fieldnames = ["produto", "status", "motivo_erro", "timestamp"]
    write_header = not os.path.exists(output_path)

    with open(output_path, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        for r in results:
            writer.writerow(
                {
                    "produto": r.produto,
                    "status": r.status,
                    "motivo_erro": r.motivo_erro,
                    "timestamp": r.timestamp,
                }
            )


def main() -> None:
    args = parse_args()
    headless = args.headless.lower() == "true"

    produtos = read_products(args.input)

    driver = None
    all_results: List[ProductResult] = []
    try:
        driver = create_driver(headless=headless)
        login(driver)

        # Adiciona produtos
        for produto in produtos:
            result = add_product_to_cart(driver, produto)
            if result:
                all_results.append(result)

        # Valida que todos os produtos bem-sucedidos estão no carrinho
        produtos_sucesso = [r.produto for r in all_results if r.status == "sucesso"]
        if produtos_sucesso:
            go_to_cart_and_validate_products(driver, produtos_sucesso)

        # Checkout e finalização (somente se houver ao menos um produto no carrinho)
        if produtos_sucesso:
            mensagem = checkout_and_finish(driver, args.screenshot_dir)
            print(f"Mensagem de confirmação: {mensagem}")
        else:
            print("Nenhum produto foi adicionado com sucesso. Checkout não será executado.")
    finally:
        # Grava log mesmo em caso de erro
        if all_results:
            write_log(all_results, args.log_output)

        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass


if __name__ == "__main__":
    main()


