import requests
import json
import time
import os
from pathlib import Path

# Configurações
BASE_URL = "http://localhost:5000"
TEST_URL = "https://vitrinetecnologica.mec.gov.br/patentes-de-invencao/200-patente200"  # Altere para uma URL real para teste
TEST_API_KEY = os.getenv("API_KEY")  # Altere para uma chave real

def print_response(response, description):
    """Função auxiliar para imprimir respostas"""
    print(f"\n{'='*60}")
    print(f"📡 {description}")
    print(f"{'='*60}")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        try:
            data = response.json()
            print(f"✅ Sucesso: {data.get('message', 'Operação concluída')}")
            if 'data' in data:
                print(f"📊 Dados: {json.dumps(data['data'], indent=2, ensure_ascii=False)}")
        except:
            print(f"Resposta: {response.text}")
    else:
        try:
            error_data = response.json()
            print(f"❌ Erro: {error_data.get('error', 'Erro desconhecido')}")
        except:
            print(f"Resposta: {response.text}")

def test_status():
    """Testa o endpoint de status"""
    print("🧪 Testando endpoint de status...")
    response = requests.get(f"{BASE_URL}/status")
    print_response(response, "STATUS DO SISTEMA")

def test_set_api_key():
    """Testa a configuração da API Key"""
    print("🧪 Testando configuração de API Key...")
    payload = {"api_key": TEST_API_KEY}
    response = requests.post(f"{BASE_URL}/set-api-key", json=payload)
    print_response(response, "CONFIGURAR API KEY")

def test_get_api_key():
    """Testa a recuperação da API Key"""
    print("🧪 Testando recuperação de API Key...")
    response = requests.get(f"{BASE_URL}/get-api-key")
    print_response(response, "RECUPERAR API KEY")

def test_process_url():
    """Testa o processamento de URL"""
    print("🧪 Testando processamento de URL...")
    payload = {
        "url": TEST_URL,
        "output_type": "flyer"
    }
    response = requests.post(f"{BASE_URL}/process", json=payload)
    print_response(response, "PROCESSAR URL")
    
    # Aguardar um pouco para o processamento em background
    if response.status_code == 200:
        print("⏳ Aguardando processamento em background...")
        time.sleep(3)

def test_get_json():
    """Testa a recuperação do JSON"""
    print("🧪 Testando recuperação de JSON...")
    response = requests.get(f"{BASE_URL}/get-json")
    print_response(response, "RECUPERAR JSON")

def test_generate_pdf():
    """Testa a geração de PDF com dados de exemplo"""
    print("🧪 Testando geração de PDF...")
    
    # Dados de exemplo para o PDF
    sample_data = {
        "nome_do_produto": "Sistema Inteligente de Gestão",
        "tipo_do_produto": "Software Empresarial",
        "descricao_do_produto": "Sistema completo para gestão empresarial com IA integrada para análise preditiva e automação de processos.",
        "vantagens_do_produto": [
            "Redução de custos operacionais em até 40%",
            "Interface intuitiva e fácil de usar",
            "Relatórios em tempo real",
            "Integração com principais ERPs do mercado",
            "Suporte 24/7 especializado"
        ],
        "numero_da_patente": "BR102023000001",
        "supervisores_contato": {
            "email": "comercial@empresa.com",
            "telefone": "+55 (11) 99999-9999"
        },
        "tags_relacionadas_ao_produto": [
            "gestão", "IA", "automação", "empresarial", "software", "produtividade"
        ]
    }
    
    payload = {"dados": sample_data}
    response = requests.post(f"{BASE_URL}/gerar-pdf", json=payload)
    print_response(response, "GERAR PDF")

def test_download_pdf():
    """Testa o download do PDF"""
    print("🧪 Testando download de PDF...")
    response = requests.get(f"{BASE_URL}/download-pdf")
    
    if response.status_code == 200:
        # Salva o PDF localmente para verificação
        with open("generatedtest.html", "wb") as f:
            f.write(response.content)
        print("✅ PDF baixado e salvo como 'generatedtest.html'")
    else:
        print_response(response, "DOWNLOAD PDF")

def test_error_cases():
    """Testa casos de erro"""
    print("🧪 Testando casos de erro...")
    
    # Teste 1: URL inválida
    print("\n🔴 Testando URL inválida...")
    payload = {"url": ""}
    response = requests.post(f"{BASE_URL}/process", json=payload)
    print_response(response, "URL INVÁLIDA")
    
    # Teste 2: Dados vazios para PDF
    print("\n🔴 Testando dados vazios para PDF...")
    payload = {"dados": {}}
    response = requests.post(f"{BASE_URL}/gerar-pdf", json=payload)
    print_response(response, "DADOS VAZIOS PDF")
    
    # Teste 3: API Key inválida
    print("\n🔴 Testando API Key inválida...")
    payload = {"api_key": ""}
    response = requests.post(f"{BASE_URL}/set-api-key", json=payload)
    print_response(response, "API KEY INVÁLIDA")

def main():
    """Função principal para executar todos os testes"""
    print("🚀 INICIANDO TESTES DA API FLASK")
    print("📍 URL Base:", BASE_URL)
    print("⚠️  Certifique-se de que o servidor Flask está rodando!")
    print()
    
    try:
        # Testes básicos
        test_status()
        test_set_api_key()
        test_get_api_key()
        
        # Testes de funcionalidade principal
        test_process_url()
        test_get_json()
        test_generate_pdf()
        test_download_pdf()
        
        # Testes de erro
        test_error_cases()
        
        print("\n🎉 TODOS OS TESTES CONCLUÍDOS!")
        
    except requests.exceptions.ConnectionError:
        print("❌ ERRO: Não foi possível conectar ao servidor Flask!")
        print("💡 Certifique-se de que o servidor está rodando em http://localhost:5000")
        print("💡 Execute: python server/main.py")
    
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")

if __name__ == "__main__":
    main()