from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import threading
import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv, set_key
import logging

# Configurar logging
logging.basicConfig(level=logging.DEBUG)

# Importações das funções com tratamento de erro
try:
    from scraper.scraper import fetch_rendered_html, WebExtractionError
    from scraper.contentgen import create_flyer_html, generate_flyer_from_json
    from scraper.ai_parser import process_html_with_ai, ParserError
    MODULES_LOADED = True
except ImportError as e:
    print(f"⚠️  Aviso: Alguns módulos não puderam ser carregados: {e}")
    MODULES_LOADED = False

# Configurar caminhos base
BASE_DIR = Path(__file__).parent
env_path = BASE_DIR / ".env"
load_dotenv(env_path)

app = Flask(__name__)

# CORREÇÃO CORS: Permitir todas as origens durante o desenvolvimento
CORS(app, resources={r"/*": {"origins": "*"}})

# Caminhos dos arquivos - CONVERTIDOS PARA Path
CHROMEDRIVER_PATH = BASE_DIR / "chromedriver" / "chromedriver.exe"
OUTPUT_DIR = Path("./scraper/output")
JSON_OUTPUT_PATH = OUTPUT_DIR / "summary.json"
HTML_OUTPUT_PATH = OUTPUT_DIR / "rendered_page.html"
GENERATED_HTML_PATH = OUTPUT_DIR / "generated.html"

# Configurar caminhos para frontend
CLIENT_DIR = BASE_DIR / ".." / "client"
HOME_DIR = CLIENT_DIR / "home"
GLOBAL_DIR = CLIENT_DIR / "global"

print(f"🔍 DEBUG - CLIENT_DIR: {CLIENT_DIR}")
print(f"🔍 DEBUG - HOME_DIR: {HOME_DIR}")
print(f"🔍 DEBUG - GLOBAL_DIR: {GLOBAL_DIR}")
print(f"🔍 DEBUG - HOME_DIR exists: {os.path.exists(HOME_DIR)}")
print(f"🔍 DEBUG - GLOBAL_DIR exists: {os.path.exists(GLOBAL_DIR)}")

# Variável global para acompanhar o processamento
processing_status = {
    "in_progress": False,
    "current_step": None,
    "last_error": None,
    "last_success": None
}

class APIError(Exception):
    """Exceção base para erros da API"""
    pass

class InvalidRequestError(APIError):
    """Erro quando a requisição é inválida"""
    pass

class ProcessingError(APIError):
    """Erro durante o processamento"""
    pass

class ModuleNotLoadedError(APIError):
    """Erro quando módulos não estão carregados"""
    pass

def update_processing_status(step: str, in_progress: bool = True, error: str = None):
    """Atualiza o status do processamento"""
    processing_status["current_step"] = step
    processing_status["in_progress"] = in_progress
    processing_status["last_error"] = error
    if not in_progress and not error:
        processing_status["last_success"] = time.time()

def validate_modules():
    """Valida se todos os módulos necessários estão carregados"""
    if not MODULES_LOADED:
        raise ModuleNotLoadedError("Módulos do scraper não puderam ser carregados. Verifique as dependências.")

# ==================== ROTAS DO FRONTEND ====================

@app.route('/')
def serve_index():
    """Serve a página principal"""
    print(f"📄 Servindo index.html de: {HOME_DIR}")
    return send_from_directory(HOME_DIR, "index.html")

@app.route('/<filename>')
def serve_home_files(filename):
    """Serve arquivos da pasta home (style.css, etc)"""
    print(f"📄 Servindo {filename} de: {HOME_DIR}")
    return send_from_directory(HOME_DIR, filename)

@app.route('/global/<path:subpath>')
def serve_global_files(subpath):
    """Serve arquivos da pasta global (JS, CSS global)"""
    print(f"🌐 Servindo global/{subpath} de: {GLOBAL_DIR}")
    return send_from_directory(GLOBAL_DIR, subpath)

@app.route('/debug/files')
def debug_files():
    """Debug: lista todos os arquivos disponíveis"""
    files = {
        "home_files": [],
        "global_files": []
    }
    
    if os.path.exists(HOME_DIR):
        files["home_files"] = os.listdir(HOME_DIR)
    
    if os.path.exists(GLOBAL_DIR):
        for root, dirs, file_list in os.walk(GLOBAL_DIR):
            relative_path = os.path.relpath(root, GLOBAL_DIR)
            if relative_path == ".":
                relative_path = ""
            for file in file_list:
                files["global_files"].append(os.path.join(relative_path, file))
    
    return jsonify(files)

# ==================== ROTAS DA API ====================

@app.route("/process", methods=["POST"])
def process():
    """
    Inicia o processamento de uma URL para extração e geração de conteúdo.
    """
    try:
        validate_modules()
        
        data = request.json
        if not data:
            raise InvalidRequestError("Dados da requisição não fornecidos")
        
        url = data.get("url")
        output_type = data.get("output_type", "flyer")

        if not url or not isinstance(url, str):
            raise InvalidRequestError("Parâmetro 'url' inválido ou não fornecido")

        if processing_status["in_progress"]:
            return jsonify({"error": "Já existe um processamento em andamento"}), 409

        # Iniciar processamento em thread separada
        threading.Thread(target=process_data, args=(url, output_type)).start()
        
        return jsonify({
            "message": "Processamento iniciado com sucesso", 
            "url": url,
            "output_type": output_type
        }), 200

    except (InvalidRequestError, ModuleNotLoadedError) as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Erro interno: {str(e)}"}), 500

def process_data(url: str, output_type: str):
    """
    Processa os dados em background.
    """
    try:
        update_processing_status("iniciando")
        print(f"🔹 Iniciando processamento de: {url}")
        
        # Garantir que o diretório de output existe
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Etapa 1: Extração HTML
        update_processing_status("extraindo_html")
        print("🕷️  Etapa 1: Extraindo HTML...")
        fetch_rendered_html(url, str(CHROMEDRIVER_PATH))
        
        # Verificar se o HTML foi salvo
        if not HTML_OUTPUT_PATH.exists():
            raise WebExtractionError("HTML não foi salvo após a extração")
        
        html_size = HTML_OUTPUT_PATH.stat().st_size
        print(f"✅ HTML extraído e salvo ({html_size} bytes)")

        # Pequena pausa entre etapas
        time.sleep(2)

        # Etapa 2: Processamento com IA
        update_processing_status("processando_ia")
        print("🤖 Etapa 2: Processando com IA...")
        process_html_with_ai()
        
        # Verificar se o JSON foi salvo
        if not JSON_OUTPUT_PATH.exists():
            raise ParserError("JSON não foi gerado pelo parser")
        
        json_size = JSON_OUTPUT_PATH.stat().st_size
        print(f"✅ Conteúdo processado com IA ({json_size} bytes)")

        # Processamento concluído com sucesso
        update_processing_status("concluido", in_progress=False)
        notify_frontend(url, output_type, success=True)
        
    except (WebExtractionError, ParserError) as e:
        error_msg = str(e)
        print(f"❌ Erro no processamento: {error_msg}")
        update_processing_status("erro", in_progress=False, error=error_msg)
        notify_frontend(url, output_type, success=False, error=error_msg)
    except Exception as e:
        error_msg = f"Erro inesperado: {str(e)}"
        print(f"❌ {error_msg}")
        update_processing_status("erro", in_progress=False, error=error_msg)
        notify_frontend(url, output_type, success=False, error=error_msg)

def notify_frontend(url: str, output_type: str, success: bool, error: str = None):
    """
    Notifica o frontend sobre o status do processamento.
    """
    status = "sucesso" if success else "erro"
    message = f"Processamento de {url} concluído com {status}"
    
    if error:
        message += f": {error}"
    
    print(f"📢 {message}")

@app.route("/process-status", methods=["GET"])
def get_process_status():
    """
    Retorna o status atual do processamento.
    """
    try:
        status_info = {
            "in_progress": processing_status["in_progress"],
            "current_step": processing_status["current_step"],
            "last_error": processing_status["last_error"],
            "last_success": processing_status["last_success"],
            "files": {
                "html_exists": HTML_OUTPUT_PATH.exists(),
                "json_exists": JSON_OUTPUT_PATH.exists(),
                "generated_html_exists": GENERATED_HTML_PATH.exists(),
                "html_size": HTML_OUTPUT_PATH.stat().st_size if HTML_OUTPUT_PATH.exists() else 0,
                "json_size": JSON_OUTPUT_PATH.stat().st_size if JSON_OUTPUT_PATH.exists() else 0,
            }
        }
        
        return jsonify({
            "message": "Status do processamento",
            "status": status_info
        }), 200

    except Exception as e:
        return jsonify({"error": f"Erro ao verificar status: {str(e)}"}), 500

@app.route("/get-json", methods=["GET"])
def get_json():
    """
    Retorna o conteúdo do arquivo JSON mais recente gerado.
    """
    try:
        if not JSON_OUTPUT_PATH.exists():
            raise ProcessingError("Arquivo JSON não encontrado - processe uma URL primeiro")

        with open(JSON_OUTPUT_PATH, "r", encoding="utf-8") as json_file:
            json_data = json.load(json_file)

        return jsonify({
            "message": "JSON recuperado com sucesso",
            "data": json_data
        }), 200

    except ProcessingError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        return jsonify({"error": f"Erro ao acessar JSON: {str(e)}"}), 500

@app.route("/get-api-key", methods=["GET"])
def get_api_key():
    """
    Retorna a API Key atual ou false se não houver.
    """
    try:
        api_key = os.getenv("API_KEY")

        if not api_key or not api_key.strip():
            return jsonify(False), 200

        return jsonify({
            "message": "Status da API Key recuperado com sucesso",
            "api_key_configured": True,
            "api_key": "••••••••" + api_key[-4:] if len(api_key) > 4 else api_key
        }), 200

    except Exception as e:
        return jsonify({"error": f"Erro ao recuperar API Key: {str(e)}"}), 500

@app.route("/set-api-key", methods=["POST"])
def set_api_key():
    """
    Define uma nova API Key.
    """
    try:
        data = request.json
        if not data:
            raise InvalidRequestError("Dados da requisição não fornecidos")

        api_key = data.get("api_key")
        if not api_key or not isinstance(api_key, str):
            raise InvalidRequestError("API Key inválida ou não fornecida")

        # Salvar a API Key no arquivo .env
        set_key(str(env_path), "API_KEY", api_key)

        return jsonify({
            "message": "API Key salva com sucesso!"
        }), 200

    except InvalidRequestError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Erro ao salvar API Key: {str(e)}"}), 500

@app.route("/gerar-html", methods=["POST"])
def gerar_html():
    """
    Gera um HTML a partir dos dados fornecidos.
    """
    try:
        validate_modules()
        
        data = request.json
        if not data:
            raise InvalidRequestError("Dados da requisição não fornecidos")

        dados = data.get("dados")
        if not dados:
            raise InvalidRequestError("Nenhum dado recebido para gerar o HTML")

        # Garantir que o diretório existe
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # Gerar HTML
        caminho_html = create_flyer_html(
            dados_json=dados, 
            nome_arquivo=str(GENERATED_HTML_PATH)
        )

        return jsonify({
            "message": "HTML gerado com sucesso!",
            "caminho_html": caminho_html
        }), 200

    except InvalidRequestError as e:
        return jsonify({"error": str(e)}), 400
    except PDFGenerationError as e:
        return jsonify({"error": f"Erro na geração do HTML: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": f"Erro interno: {str(e)}"}), 500

@app.route("/download-html", methods=["GET"])
def download_html():
    """
    Faz download do HTML gerado.
    """
    try:
        html_path = request.args.get("path", "")
        if not html_path:
            html_path = GENERATED_HTML_PATH
        else:
            html_path = OUTPUT_DIR / Path(html_path).name
        
        if not html_path.exists():
            raise ProcessingError("HTML não encontrado - gere um HTML primeiro")

        return send_file(str(html_path), as_attachment=True)

    except ProcessingError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        return jsonify({"error": f"Erro ao fazer download: {str(e)}"}), 500

@app.route("/view-html", methods=["GET"])
def view_html():
    """
    Retorna o conteúdo do HTML gerado para visualização.
    """
    try:
        if not GENERATED_HTML_PATH.exists():
            raise ProcessingError("HTML não encontrado - gere um HTML primeiro")

        with open(GENERATED_HTML_PATH, "r", encoding="utf-8") as html_file:
            html_content = html_file.read()

        return jsonify({
            "message": "HTML recuperado com sucesso",
            "html": html_content
        }), 200

    except ProcessingError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        return jsonify({"error": f"Erro ao acessar HTML: {str(e)}"}), 500

@app.route("/status", methods=["GET"])
def status():
    """
    Retorna o status do sistema.
    """
    try:
        status_info = {
            "system": "operational",
            "modules_loaded": MODULES_LOADED,
            "chromedriver_available": CHROMEDRIVER_PATH.exists(),
            "api_key_configured": bool(os.getenv("API_KEY")),
            "files": {
                "html_exists": HTML_OUTPUT_PATH.exists(),
                "json_exists": JSON_OUTPUT_PATH.exists(),
                "generated_html_exists": GENERATED_HTML_PATH.exists(),
            },
            "processing": {
                "in_progress": processing_status["in_progress"],
                "current_step": processing_status["current_step"]
            }
        }
        
        return jsonify({
            "message": "Status do sistema",
            "status": status_info
        }), 200

    except Exception as e:
        return jsonify({"error": f"Erro ao verificar status: {str(e)}"}), 500

@app.route("/debug-processing", methods=["GET"])
def debug_processing():
    """
    Endpoint de debug para verificar o status do processamento
    """
    try:
        json_exists = JSON_OUTPUT_PATH.exists()
        json_data = None
        
        if json_exists:
            try:
                with open(JSON_OUTPUT_PATH, "r", encoding="utf-8") as f:
                    json_data = json.load(f)
            except Exception as e:
                json_data = {"error": f"Erro ao ler JSON: {str(e)}"}
        
        return jsonify({
            "processing_status": processing_status,
            "json_exists": json_exists,
            "json_size": JSON_OUTPUT_PATH.stat().st_size if json_exists else 0,
            "json_content_sample": list(json_data.keys()) if json_data and isinstance(json_data, dict) else None,
            "current_time": time.time()
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Erro no debug: {str(e)}"}), 500

@app.route("/clear-cache", methods=["POST"])
def clear_cache():
    """
    Limpa arquivos de cache antigos
    """
    try:
        # Limpar arquivos de output
        files_to_clear = [JSON_OUTPUT_PATH, HTML_OUTPUT_PATH, GENERATED_HTML_PATH]
        cleared_files = []
        
        for file_path in files_to_clear:
            if file_path.exists():
                file_path.unlink()
                cleared_files.append(file_path.name)
        
        # Resetar status de processamento
        processing_status.update({
            "in_progress": False,
            "current_step": None,
            "last_error": None,
            "last_success": None
        })
        
        return jsonify({
            "message": "Cache limpo com sucesso",
            "cleared_files": cleared_files
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Erro ao limpar cache: {str(e)}"}), 500

@app.route("/debug-json", methods=["GET"])
def debug_json():
    """
    Endpoint para debug do JSON - retorna status detalhado
    """
    try:
        json_exists = JSON_OUTPUT_PATH.exists()
        json_content = None
        json_size = 0
        
        if json_exists:
            json_size = JSON_OUTPUT_PATH.stat().st_size
            try:
                with open(JSON_OUTPUT_PATH, "r", encoding="utf-8") as f:
                    json_content = json.load(f)
            except Exception as e:
                json_content = {"error": f"Erro ao ler JSON: {str(e)}"}
        
        return jsonify({
            "json_exists": json_exists,
            "json_size": json_size,
            "json_path": str(JSON_OUTPUT_PATH),
            "json_ready": json_exists and json_size > 100,
            "processing_status": processing_status,
            "sample_data": list(json_content.keys()) if json_content and isinstance(json_content, dict) else None
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Erro no debug: {str(e)}"}), 500

@app.route("/debug-test", methods=["POST"])
def debug_test():
    """
    Endpoint para testes de debug.
    """
    try:
        data = request.json or {}
        test_type = data.get("test_type", "all")
        
        results = {
            "modules_loaded": MODULES_LOADED,
            "chromedriver_exists": CHROMEDRIVER_PATH.exists(),
            "output_dir_exists": OUTPUT_DIR.exists(),
            "api_key_configured": bool(os.getenv("API_KEY")),
            "env_file_exists": env_path.exists()
        }
        
        return jsonify({
            "message": "Teste de debug executado",
            "results": results
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Erro no teste de debug: {str(e)}"}), 500

# Error handlers globais
@app.errorhandler(APIError)
def handle_api_error(error):
    return jsonify({"error": str(error)}), 400

@app.errorhandler(404)
def handle_not_found(error):
    return jsonify({"error": "Endpoint não encontrado"}), 404

@app.errorhandler(500)
def handle_internal_error(error):
    return jsonify({"error": "Erro interno do servidor"}), 500

if __name__ == "__main__":
    # Garantir que os diretórios existam
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    print("🚀 Servidor Flask iniciando...")
    print("📁 Diretório base:", BASE_DIR)
    print("🔑 Arquivo .env:", env_path)
    print("📄 Diretório de output:", OUTPUT_DIR)
    print("🌐 ChromeDriver:", CHROMEDRIVER_PATH)
    print("✅ ChromeDriver existe:", CHROMEDRIVER_PATH.exists())
    print("📦 Módulos carregados:", MODULES_LOADED)
    
    if not MODULES_LOADED:
        print("⚠️  AVISO: Alguns módulos não foram carregados. Verifique as dependências.")
    
    app.run(debug=True, host="0.0.0.0", port=5000)