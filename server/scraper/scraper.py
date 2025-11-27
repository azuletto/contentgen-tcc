# server/scraper/scraper.py
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
import time
import os
import subprocess
from pathlib import Path
import sys
import traceback
import logging
from datetime import datetime
import re

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper_debug.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Adiciona o diretório pai ao path para importações
current_dir = Path(__file__).parent
server_dir = current_dir.parent
sys.path.append(str(server_dir))

class WebExtractionError(Exception):
    """Exceção base para erros de extração web"""
    pass

class BrowserNotFoundError(WebExtractionError):
    """Erro quando nenhum navegador é encontrado"""
    pass

class PageLoadTimeoutError(WebExtractionError):
    """Erro quando o tempo de carregamento da página expira"""
    pass

class InvalidURLError(WebExtractionError):
    """Erro quando a URL é inválida"""
    pass

class EmptyContentError(WebExtractionError):
    """Erro quando o conteúdo extraído está vazio"""
    pass

class ParserExecutionError(WebExtractionError):
    """Erro durante a execução do parser"""
    pass

class FileSaveError(WebExtractionError):
    """Erro ao salvar arquivo"""
    pass

class DriverInitError(WebExtractionError):
    """Erro ao inicializar o driver"""
    pass

class WebExtractor:
    def __init__(self, driver_path: str = None):
        """
        Inicializa o extrator web apenas para Chrome/Chromium.
        """
        self.driver_path = driver_path
        self.driver = None
        self.browser_type = None
        self.start_time = None
        self.setup_driver()
    
    def _log_step(self, step: str, status: str = "INFO", details: str = ""):
        """Log consistente para cada etapa"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        emoji = "🔧" if status == "INFO" else "✅" if status == "SUCCESS" else "❌"
        message = f"{emoji} [{timestamp}] {step}"
        if details:
            message += f" - {details}"
        
        logger.info(message)
        print(message)

    def _clean_html_content(self, html: str) -> str:
        """
        Remove tags que não contêm conteúdo relevante como script, style, link, etc.
        """
        self._log_step("Limpando HTML de tags não essenciais", "INFO")
        
        original_size = len(html)
        
        # Remove tags script e seu conteúdo
        html = re.sub(r'<script\b[^>]*>[\s\S]*?</script>', '', html, flags=re.IGNORECASE)
        
        # Remove tags style e seu conteúdo
        html = re.sub(r'<style\b[^>]*>[\s\S]*?</style>', '', html, flags=re.IGNORECASE)
        
        # Remove tags link (stylesheet, icon, etc)
        html = re.sub(r'<link\b[^>]*>', '', html, flags=re.IGNORECASE)
        
        # Remove tags meta
        html = re.sub(r'<meta\b[^>]*>', '', html, flags=re.IGNORECASE)
        
        # Remove tags noscript
        html = re.sub(r'<noscript\b[^>]*>[\s\S]*?</noscript>', '', html, flags=re.IGNORECASE)
        
        # Remove comentários HTML
        html = re.sub(r'<!--[\s\S]*?-->', '', html)
        
        # Remove múltiplos espaços em branco consecutivos
        html = re.sub(r'\s+', ' ', html)
        
        # Remove espaços em branco no início e fim de linhas
        html = '\n'.join(line.strip() for line in html.split('\n') if line.strip())
        
        cleaned_size = len(html)
        reduction = original_size - cleaned_size
        reduction_percent = (reduction / original_size) * 100 if original_size > 0 else 0
        
        self._log_step("HTML limpo", "SUCCESS", 
                      f"Redução: {reduction:,} bytes ({reduction_percent:.1f}%) - "
                      f"De: {original_size:,} para {cleaned_size:,} caracteres")
        
        return html
    
    def _find_chrome_browsers(self):
        """Encontra Chrome ou Chromium no sistema"""
        self._log_step("Procurando navegadores Chrome/Chromium")
        
        browsers = [
            {
                'name': 'Chrome',
                'paths': self._get_chrome_paths(),
                'commands': ['chrome', 'google-chrome']
            },
            {
                'name': 'Chromium', 
                'paths': self._get_chromium_paths(),
                'commands': ['chromium', 'chromium-browser']
            }
        ]
        
        found_browsers = []
        
        for browser in browsers:
            # Verifica caminhos
            for path in browser['paths']:
                if os.path.exists(path):
                    found_browsers.append((browser['name'], path))
                    self._log_step(f"Encontrado {browser['name']}", "SUCCESS", f"Path: {path}")
            
            # Verifica comandos
            for cmd in browser['commands']:
                try:
                    if sys.platform.startswith('win'):
                        result = subprocess.run(['where', cmd], capture_output=True, text=True, timeout=10)
                    else:
                        result = subprocess.run(['which', cmd], capture_output=True, text=True, timeout=10)
                    
                    if result.returncode == 0:
                        full_path = result.stdout.strip().split('\n')[0]
                        found_browsers.append((browser['name'], full_path))
                        self._log_step(f"Encontrado {browser['name']} via comando", "SUCCESS", f"Comando: {cmd}, Path: {full_path}")
                        
                except subprocess.TimeoutExpired:
                    self._log_step(f"Timeout ao procurar comando {cmd}", "INFO")
                except Exception as e:
                    self._log_step(f"Erro ao procurar comando {cmd}", "INFO", str(e))
        
        if found_browsers:
            # Prefere Chrome sobre Chromium
            for name, path in found_browsers:
                if name == 'Chrome':
                    self._log_step(f"Selecionado {name}", "SUCCESS", f"Path: {path}")
                    return name, path
            
            # Se não encontrou Chrome, usa Chromium
            name, path = found_browsers[0]
            self._log_step(f"Selecionado {name}", "SUCCESS", f"Path: {path}")
            return name, path
        
        # Log detalhado do que foi verificado
        self._log_step("Navegador não encontrado - caminhos verificados:", "ERROR")
        for browser in browsers:
            for path in browser['paths']:
                exists = "EXISTS" if os.path.exists(path) else "MISSING"
                self._log_step(f"  {browser['name']}: {path} - {exists}", "INFO")
        
        raise BrowserNotFoundError("Chrome ou Chromium não encontrado no sistema!")

    def _get_chrome_paths(self):
        """Retorna caminhos comuns do Chrome"""
        paths = []
        if sys.platform.startswith('win'):
            paths = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
                os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
            ]
        elif sys.platform.startswith('darwin'):
            paths = [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Users/Shared/Google/Chrome/Google Chrome"
            ]
        else:  # Linux
            paths = [
                "/usr/bin/google-chrome",
                "/usr/bin/google-chrome-stable",
                "/opt/google/chrome/chrome",
                "/snap/bin/google-chrome"
            ]
        
        self._log_step(f"Paths do Chrome verificados: {len(paths)}", "INFO")
        return paths

    def _get_chromium_paths(self):
        """Retorna caminhos comuns do Chromium"""
        paths = []
        if sys.platform.startswith('win'):
            paths = [
                r"C:\Program Files\Chromium\Application\chrome.exe",
                r"C:\Users\{}\AppData\Local\Chromium\Application\chrome.exe".format(os.getenv('USERNAME')),
            ]
        elif sys.platform.startswith('darwin'):
            paths = [
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
                "/usr/local/bin/chromium"
            ]
        else:  # Linux
            paths = [
                "/usr/bin/chromium",
                "/usr/bin/chromium-browser",
                "/snap/bin/chromium",
                "/usr/local/bin/chromium"
            ]
        
        self._log_step(f"Paths do Chromium verificados: {len(paths)}", "INFO")
        return paths

    def setup_driver(self):
        """Configura o driver do Chrome/Chromium"""
        try:
            self.start_time = datetime.now()
            self._log_step("Iniciando configuração do driver")
            
            # Detecta o navegador
            self.browser_type, browser_path = self._find_chrome_browsers()
            self._log_step(f"Inicializando {self.browser_type}", "INFO", f"Path: {browser_path}")
            
            # Configura opções do Chrome
            options = ChromeOptions()
            options.binary_location = browser_path
            
            # Argumentos para melhor estabilidade
            options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_argument("--disable-extensions")
            options.add_argument("--disable-plugins")
            options.add_argument("--disable-images" if os.getenv('DISABLE_IMAGES') else "--enable-images")
            
            options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # Configurações de performance
            options.add_argument("--disable-background-timer-throttling")
            options.add_argument("--disable-backgrounding-occluded-windows")
            options.add_argument("--disable-renderer-backgrounding")
            
            self._log_step("Configurando ChromeDriver")
            
            # CORREÇÃO: Caminhos relativos consistentes
            base_dir = Path(__file__).parent.parent  # server directory
            chromedriver_path = base_dir / "chromedriver" / "chromedriver.exe"
            alternative_paths = [
                base_dir / "chromedriver" / "chromedriver",
                Path("chromedriver/chromedriver.exe"),
                Path("chromedriver/chromedriver")
            ]
            
            service = None
            if chromedriver_path.exists():
                service = ChromeService(str(chromedriver_path))
                self._log_step("ChromeDriver encontrado", "SUCCESS", f"Path: {chromedriver_path}")
            else:
                # Tenta caminhos alternativos
                for alt_path in alternative_paths:
                    if alt_path.exists():
                        service = ChromeService(str(alt_path))
                        self._log_step("ChromeDriver encontrado (alternativo)", "SUCCESS", f"Path: {alt_path}")
                        break
                
                if not service:
                    service = ChromeService()
                    self._log_step("Usando ChromeDriver automático", "INFO")
            
            self._log_step("Criando instância do WebDriver")
            self.driver = webdriver.Chrome(service=service, options=options)
            
            # Configurações do driver
            self.driver.set_page_load_timeout(45)
            self.driver.implicitly_wait(15)
            self.driver.set_script_timeout(30)
            
            # Executa script para evitar detecção
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            elapsed = (datetime.now() - self.start_time).total_seconds()
            self._log_step(f"{self.browser_type} inicializado", "SUCCESS", f"Tempo: {elapsed:.2f}s")
            
        except WebDriverException as e:
            self._log_step("Erro WebDriver", "ERROR", f"Detalhes: {str(e)}")
            logger.error(f"WebDriverException: {traceback.format_exc()}")
            raise DriverInitError(f"Erro ao configurar {self.browser_type}: {str(e)}")
        except Exception as e:
            self._log_step("Erro inesperado na configuração", "ERROR", f"Detalhes: {str(e)}")
            logger.error(f"Exception in setup_driver: {traceback.format_exc()}")
            raise DriverInitError(f"Erro inesperado ao configurar driver: {str(e)}")

    def wait_for_page_load(self, timeout: int = 30):
        """
        Aguarda o carregamento completo da página.
        """
        self._log_step("Aguardando carregamento da página", "INFO", f"Timeout: {timeout}s")
        
        try:
            # Espera pelo estado completo
            WebDriverWait(self.driver, timeout).until(
                lambda driver: driver.execute_script("return document.readyState") == "complete"
            )
            
            # Espera adicional para elementos críticos
            WebDriverWait(self.driver, 10).until(
                lambda driver: driver.execute_script("""
                    return document.body && document.body.children.length > 0
                """)
            )
            
            self._log_step("Página carregada completamente", "SUCCESS")
            
        except TimeoutException:
            self._log_step("Timeout no carregamento", "ERROR", f"Timeout após {timeout}s")
            # Tenta verificar o estado atual
            try:
                ready_state = self.driver.execute_script("return document.readyState")
                self._log_step(f"Estado atual da página: {ready_state}", "INFO")
            except:
                self._log_step("Não foi possível verificar estado da página", "ERROR")
            
            raise PageLoadTimeoutError(f"A página não carregou completamente em {timeout} segundos")
        except Exception as e:
            self._log_step("Erro inesperado no carregamento", "ERROR", f"Detalhes: {str(e)}")
            raise

    def validate_url(self, url: str) -> str:
        """
        Valida e formata a URL.
        """
        self._log_step("Validando URL", "INFO", f"URL: {url}")
        
        if not url or not isinstance(url, str):
            raise InvalidURLError("URL inválida ou vazia")
        
        url = url.strip()
        
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
            self._log_step("URL formatada", "INFO", f"URL final: {url}")
        
        # Validação básica de formato
        if len(url) < 10 or ' ' in url:
            raise InvalidURLError(f"URL malformada: {url}")
        
        self._log_step("URL validada", "SUCCESS")
        return url

    def save_rendered_html(self, html: str, output_path: Path):
        """
        Salva o HTML renderizado no arquivo especificado.
        """
        self._log_step("Salvando HTML", "INFO", f"Local: {output_path}")
        
        try:
            if not html:
                raise EmptyContentError("HTML está vazio")
            
            if len(html.strip()) < 100:
                raise EmptyContentError(f"HTML muito pequeno: {len(html)} caracteres")
            
            # Limpa o HTML antes de salvar
            cleaned_html = self._clean_html_content(html)
            
            # Cria o diretório se não existir
            output_path.parent.mkdir(parents=True, exist_ok=True)
            self._log_step("Diretório verificado/criado", "INFO", f"Path: {output_path.parent}")
            
            # Salva o arquivo
            with open(output_path, "w", encoding="utf-8") as file:
                file.write(cleaned_html)
            
            self._log_step("Arquivo escrito", "INFO", f"Tamanho: {len(cleaned_html)} caracteres")
            
            # Verifica se o arquivo foi salvo corretamente
            if not output_path.exists():
                raise FileSaveError(f"Arquivo não foi criado: {output_path}")
            
            file_size = output_path.stat().st_size
            if file_size == 0:
                raise FileSaveError(f"Arquivo está vazio: {output_path}")
            
            self._log_step("HTML salvo com sucesso", "SUCCESS", f"Tamanho do arquivo: {file_size} bytes")
            
            return True
            
        except Exception as e:
            self._log_step("Erro ao salvar HTML", "ERROR", f"Detalhes: {str(e)}")
            if isinstance(e, (EmptyContentError, FileSaveError)):
                raise
            raise FileSaveError(f"Erro ao salvar arquivo HTML: {str(e)}")

    def call_parser(self, parser_script: Path):
        """
        Chama o script parser para processar os dados extraídos.
        """
        self._log_step("Executando parser", "INFO", f"Script: {parser_script}")
        
        try:
            if not parser_script.exists():
                self._log_step("Parser não encontrado", "INFO", f"Path: {parser_script}")
                return
            
            self._log_step("Iniciando subprocesso do parser", "INFO")
            
            start_time = time.time()
            result = subprocess.run(
                [sys.executable, str(parser_script)],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,  # Aumentado para 2 minutos
                encoding='utf-8',
                errors='ignore'
            )
            
            elapsed = time.time() - start_time
            
            if result.returncode == 0:
                self._log_step("Parser executado com sucesso", "SUCCESS", f"Tempo: {elapsed:.2f}s")
                if result.stdout:
                    self._log_step("Saída do parser", "INFO", result.stdout.strip()[:200] + "..." if len(result.stdout) > 200 else result.stdout.strip())
            else:
                error_msg = result.stderr if result.stderr else "Sem mensagem de erro"
                self._log_step("Parser retornou erro", "ERROR", f"Código: {result.returncode}, Erro: {error_msg[:500]}")
                raise ParserExecutionError(f"Parser retornou código de erro {result.returncode}: {error_msg}")
                
        except subprocess.TimeoutExpired:
            self._log_step("Timeout no parser", "ERROR", "Tempo limite excedido (120s)")
            raise ParserExecutionError("Tempo limite excedido na execução do parser")
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr if e.stderr else str(e)
            self._log_step("Erro no processo do parser", "ERROR", f"Detalhes: {error_msg[:500]}")
            raise ParserExecutionError(f"Erro na execução do parser: {error_msg}")
        except Exception as e:
            self._log_step("Erro inesperado no parser", "ERROR", f"Detalhes: {str(e)}")
            raise ParserExecutionError(f"Erro inesperado ao executar parser: {str(e)}")

    def fetch_rendered_html(self, url: str) -> str:
        """
        Carrega e renderiza a página completamente.
        """
        if not self.driver:
            raise WebExtractionError("Navegador não inicializado")
        
        extraction_start = datetime.now()
        self._log_step("Iniciando extração de HTML", "INFO", f"URL: {url}")
        
        try:
            # Validar URL
            url = self.validate_url(url)
            
            self._log_step(f"Carregando página com {self.browser_type}", "INFO")
            
            # Carregar a página
            self.driver.get(url)
            self._log_step("Página carregada", "INFO")
            
            # Aguardar carregamento
            self.wait_for_page_load(45)  # Aumentado para 45 segundos
            
            # Aguardar adicional para conteúdo dinâmico
            self._log_step("Aguardando conteúdo dinâmico", "INFO")
            time.sleep(5)
            
            # Tentar rolar a página para carregar conteúdo lazy
            try:
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                self.driver.execute_script("window.scrollTo(0, 0);")
                time.sleep(1)
                self._log_step("Scroll executado para carregar conteúdo", "INFO")
            except Exception as e:
                self._log_step("Scroll não pôde ser executado", "INFO", str(e))
            
            # Capturar HTML renderizado
            html = self.driver.page_source
            self._log_step("HTML capturado", "SUCCESS", f"Tamanho: {len(html)} caracteres")
            
            # Verificar se o HTML é válido
            if not html or len(html.strip()) < 500:
                self._log_step("HTML parece muito pequeno", "WARNING", f"Apenas {len(html)} caracteres")
                # Tenta capturar o título para debug
                try:
                    title = self.driver.title
                    self._log_step("Título da página", "INFO", title)
                except:
                    self._log_step("Não foi possível obter título", "INFO")
            
            # CORREÇÃO: Caminhos consistentes - usa apenas "scraper/output"
            base_dir = Path(__file__).parent  # scraper directory
            output_dir = base_dir / "output"
            output_file_path = output_dir / "rendered_page.html"
            parser_script = base_dir / "ai_parser.py"

            self._log_step("Preparando para salvar HTML", "INFO", f"Destino: {output_file_path}")
            
            # Salvar HTML com verificação
            self.save_rendered_html(html, output_file_path)
            
            # Verificação adicional
            if not output_file_path.exists():
                raise FileSaveError("HTML não foi salvo após a extração")
            
            # Pequeno delay para garantir salvamento
            time.sleep(2)
            
            # Chamar parser (se existir)
            if parser_script.exists():
                self._log_step("Parser encontrado, executando...", "INFO")
                self.call_parser(parser_script)
            else:
                self._log_step("Parser não encontrado", "INFO", f"Path: {parser_script}")
            
            elapsed_total = (datetime.now() - extraction_start).total_seconds()
            self._log_step("Extração concluída com sucesso", "SUCCESS", f"Tempo total: {elapsed_total:.2f}s")
            
            return f"Conteúdo extraído com sucesso usando {self.browser_type}: {output_file_path}"
        
        except Exception as e:
            elapsed_total = (datetime.now() - extraction_start).total_seconds()
            self._log_step("Extração falhou", "ERROR", f"Tempo decorrido: {elapsed_total:.2f}s, Erro: {str(e)}")
            logger.error(f"Exception in fetch_rendered_html: {traceback.format_exc()}")
            raise

    def close(self):
        """Fecha o driver de forma segura"""
        if self.driver:
            try:
                self._log_step("Fechando driver", "INFO")
                self.driver.quit()
                elapsed_total = (datetime.now() - self.start_time).total_seconds() if self.start_time else 0
                self._log_step(f"{self.browser_type} fechado com sucesso", "SUCCESS", f"Tempo de vida: {elapsed_total:.2f}s")
            except Exception as e:
                self._log_step("Erro ao fechar driver", "ERROR", str(e))
                logger.error(f"Error closing driver: {traceback.format_exc()}")

def fetch_rendered_html(url: str, driver_path: str = None) -> str:
    """
    Função principal para buscar HTML renderizado.
    """
    extractor = None
    try:
        logger.info(f"🚀 INICIANDO EXTRAÇÃO - URL: {url}")
        extractor = WebExtractor(driver_path)
        result = extractor.fetch_rendered_html(url)
        logger.info(f"✅ EXTRAÇÃO CONCLUÍDA - {result}")
        return result
        
    except Exception as e:
        logger.error(f"❌ EXTRAÇÃO FALHOU - URL: {url}, Erro: {str(e)}")
        logger.error(traceback.format_exc())
        raise
    finally:
        if extractor:
            extractor.close()

# Exemplo de uso (para testes)
if __name__ == "__main__":
    try:
        URL = "https://example.com"
        print(f"🧪 TESTE INICIADO - URL: {URL}")
        result = fetch_rendered_html(URL)
        print(f"✅ TESTE CONCLUÍDO - {result}")
        
    except WebExtractionError as e:
        print(f"❌ ERRO NO TESTE: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ ERRO INESPERADO NO TESTE: {e}")
        sys.exit(1)