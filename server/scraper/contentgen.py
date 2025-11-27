import json
import os
import sys
from datetime import datetime

# Configurar caminhos base - CORRIGIDO para o local onde está sendo executado
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVER_DIR = os.path.join(BASE_DIR, "..")  # Volta um nível
SCRAPER_OUTPUT_DIR = os.path.join(SERVER_DIR, "scraper", "output")
JSON_FILE_PATH = os.path.join(SCRAPER_OUTPUT_DIR, "summary.json")
FLYER_OUTPUT_DIR = os.path.join(BASE_DIR, "..", "client", "home")

def create_flyer_html(json_data, output_file="flyer.html"):
    """
    Cria um HTML estilizado como flyer A4 a partir dos dados JSON
    """
    
    # Template HTML com CSS para formato A4 - CORRIGIDO: placeholders sem quebras de linha
    html_template = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Flyer do Produto</title>
    <style>
        @page {{
            size: A4;
            margin: 0;
        }}
        
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }}
        
        .flyer-container {{
            width: 210mm;
            height: 297mm;
            background: white;
            box-shadow: 0 20px 40px rgba(0,0,0,0.3);
            border-radius: 10px;
            overflow: hidden;
            position: relative;
        }}
        
        .header {{
            background: linear-gradient(135deg, #2c3e50 0%, #3498db 100%);
            color: white;
            padding: 30px 40px;
            text-align: center;
        }}
        
        .product-name {{
            font-size: 2.5em;
            font-weight: bold;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        
        .product-type {{
            font-size: 1.3em;
            opacity: 0.9;
            font-style: italic;
        }}
        
        .content {{
            padding: 40px;
            height: calc(100% - 200px);
        }}
        
        .section {{
            margin-bottom: 30px;
        }}
        
        .section-title {{
            color: #2c3e50;
            font-size: 1.4em;
            font-weight: bold;
            margin-bottom: 15px;
            border-bottom: 2px solid #3498db;
            padding-bottom: 5px;
        }}
        
        .description {{
            font-size: 1.1em;
            line-height: 1.6;
            color: #555;
            text-align: justify;
        }}
        
        .advantages-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
            margin-top: 10px;
        }}
        
        .advantage-item {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            border-left: 4px solid #3498db;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }}
        
        .advantage-item::before {{
            content: "✓ ";
            color: #27ae60;
            font-weight: bold;
        }}
        
        .patent-info {{
            background: #e8f4fd;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            border: 2px dashed #3498db;
        }}
        
        .patent-number {{
            font-size: 1.3em;
            font-weight: bold;
            color: #2c3e50;
        }}
        
        .supervisors-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 10px;
        }}
        
        .supervisor-card {{
            background: white;
            padding: 15px;
            border-radius: 8px;
            border: 1px solid #e0e0e0;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        
        .supervisor-name {{
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 5px;
        }}
        
        .supervisor-contact {{
            color: #666;
            font-size: 0.9em;
        }}
        
        .tags-container {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 10px;
        }}
        
        .tag {{
            background: linear-gradient(135deg, #3498db, #2980b9);
            color: white;
            padding: 8px 15px;
            border-radius: 20px;
            font-size: 0.9em;
            box-shadow: 0 2px 5px rgba(0,0,0,0.2);
        }}
        
        .footer {{
            position: absolute;
            bottom: 0;
            left: 0;
            right: 0;
            background: #2c3e50;
            color: white;
            padding: 15px 40px;
            text-align: center;
            font-size: 0.9em;
        }}
        
        .watermark {{
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%) rotate(-45deg);
            font-size: 6em;
            color: rgba(52, 152, 219, 0.1);
            font-weight: bold;
            pointer-events: none;
            user-select: none;
        }}
        
        @media print {{
            body {{
                background: white;
                padding: 0;
            }}
            
            .flyer-container {{
                box-shadow: none;
                border-radius: 0;
                width: 100%;
                height: 100%;
            }}
        }}
    </style>
</head>
<body>
    <div class="flyer-container">
        <div class="watermark">INOVAÇÃO</div>
        
        <!-- Cabeçalho -->
        <div class="header">
            <div class="product-name">{nome_do_produto}</div>
            <div class="product-type">{tipo_do_produto}</div>
        </div>
        
        <!-- Conteúdo Principal -->
        <div class="content">
            <!-- Descrição -->
            <div class="section">
                <div class="section-title">📋 Descrição do Produto</div>
                <div class="description">{descricao_do_produto}</div>
            </div>
            
            <!-- Vantagens -->
            <div class="section">
                <div class="section-title">⭐ Vantagens e Benefícios</div>
                <div class="advantages-grid">
                    {vantagens_html}
                </div>
            </div>
            
            <!-- Patente -->
            <div class="section">
                <div class="section-title">📜 Informações da Patente</div>
                <div class="patent-info">
                    <div class="patent-number">Nº da Patente: {numero_da_patente}</div>
                </div>
            </div>
            
            <!-- Supervisores -->
            <div class="section">
                <div class="section-title">👥 Contato dos Supervisores</div>
                <div class="supervisors-grid">
                    {supervisores_html}
                </div>
            </div>
            
            <!-- Tags -->
            <div class="section">
                <div class="section-title">🏷️ Tags Relacionadas</div>
                <div class="tags-container">
                    {tags_html}
                </div>
            </div>
        </div>
        
        <!-- Rodapé -->
        <div class="footer">
            Gerado em {data_geracao} | ContentGen Flyer System
        </div>
    </div>
</body>
</html>"""
    
    # Processar os dados
    nome_do_produto = json_data.get('nome_do_produto', 'Nome do Produto Não Especificado') or 'Nome do Produto Não Especificado'
    tipo_do_produto = json_data.get('tipo_do_produto', 'Tipo Não Especificado') or 'Tipo Não Especificado'
    descricao_do_produto = json_data.get('descricao_do_produto', 'Descrição não disponível.') or 'Descrição não disponível.'
    numero_da_patente = json_data.get('numero_da_patente', 'Não especificado') or 'Não especificado'
    
    # Processar vantagens
    vantagens = json_data.get('vantagens_do_produto', [])
    if not vantagens:
        vantagens = ['Vantagens não especificadas']
    
    vantagens_html = ""
    for vantagem in vantagens:
        if vantagem:  # Só adiciona se não for vazio
            vantagens_html += f'<div class="advantage-item">{vantagem}</div>'
    
    if not vantagens_html:
        vantagens_html = '<div class="advantage-item">Vantagens não especificadas</div>'
    
    # Processar supervisores
    supervisores = json_data.get('supervisores_contato', [])
    supervisores_html = ""
    
    if supervisores:
        for supervisor in supervisores:
            nome = supervisor.get('nome', 'Nome não informado')
            email = supervisor.get('email', 'Email não informado')
            telefone = supervisor.get('telefone', 'Telefone não informado')
            
            supervisores_html += f"""
                <div class="supervisor-card">
                    <div class="supervisor-name">{nome}</div>
                    <div class="supervisor-contact">📧 {email}</div>
                    <div class="supervisor-contact">📞 {telefone}</div>
                </div>
            """
    else:
        supervisores_html = '<div class="supervisor-card">Contatos não especificados</div>'
    
    # Processar tags
    tags = json_data.get('tags_relacionadas_ao_produto', [])
    tags_html = ""
    
    if tags:
        for tag in tags:
            if tag:  # Só adiciona se não for vazio
                tags_html += f'<div class="tag">{tag}</div>'
    
    if not tags_html:
        tags_html = '<div class="tag">sem-tags</div>'
    
    # Data de geração
    data_geracao = datetime.now().strftime("%d/%m/%Y às %H:%M")
    
    # Substituir placeholders no template - CORRIGIDO: usando format corretamente
    html_final = html_template.format(
        nome_do_produto=nome_do_produto,
        tipo_do_produto=tipo_do_produto,
        descricao_do_produto=descricao_do_produto,
        numero_da_patente=numero_da_patente,
        vantagens_html=vantagens_html,
        supervisores_html=supervisores_html,
        tags_html=tags_html,
        data_geracao=data_geracao
    )
    
    # Garantir que o diretório de saída existe
    os.makedirs(FLYER_OUTPUT_DIR, exist_ok=True)
    
    # Caminho completo do arquivo de saída
    output_path = os.path.join(FLYER_OUTPUT_DIR, output_file)
    
    # Salvar arquivo
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_final)
    
    print(f"✅ Flyer HTML gerado com sucesso: {output_path}")
    return output_path

def generate_flyer_from_json():
    """
    Gera um flyer a partir do arquivo JSON no servidor
    """
    try:
        print(f"📁 Procurando JSON em: {JSON_FILE_PATH}")
        
        if not os.path.exists(JSON_FILE_PATH):
            print(f"❌ Arquivo JSON não encontrado: {JSON_FILE_PATH}")
            print("💡 Execute o processamento primeiro para gerar o summary.json")
            return None
        
        with open(JSON_FILE_PATH, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        print("📦 Dados JSON carregados com sucesso")
        
        # Verificar se é a estrutura esperada (com data wrapper)
        if 'data' in json_data:
            json_data = json_data['data']
            print("🔍 Estrutura 'data' encontrada, extraindo dados...")
        
        # Verificar se temos os campos necessários
        campos_necessarios = ['nome_do_produto', 'tipo_do_produto', 'descricao_do_produto']
        campos_encontrados = [campo for campo in campos_necessarios if campo in json_data]
        
        print(f"🎯 Campos encontrados: {campos_encontrados}")
        print(f"📊 Dados disponíveis: {list(json_data.keys())}")
        
        # Gerar nome do arquivo com timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = f"flyer_{timestamp}.html"
        
        return create_flyer_html(json_data, output_file)
        
    except FileNotFoundError:
        print(f"❌ Arquivo JSON não encontrado: {JSON_FILE_PATH}")
        return None
    except json.JSONDecodeError as e:
        print(f"❌ Erro ao decodificar JSON: {e}")
        return None
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """
    Função principal para gerar o flyer
    """
    print("🚀 Iniciando geração do flyer...")
    print(f"📂 Diretório base: {BASE_DIR}")
    print(f"📂 JSON de entrada: {JSON_FILE_PATH}")
    print(f"📂 Saída do flyer: {FLYER_OUTPUT_DIR}")
    
    # Verificar se os diretórios existem
    print(f"📁 Diretório JSON existe: {os.path.exists(SCRAPER_OUTPUT_DIR)}")
    if os.path.exists(SCRAPER_OUTPUT_DIR):
        print(f"📄 Arquivos em {SCRAPER_OUTPUT_DIR}: {os.listdir(SCRAPER_OUTPUT_DIR)}")
    
    result = generate_flyer_from_json()
    
    if result:
        print(f"🎉 Flyer gerado com sucesso!")
        print(f"📍 Localização: {result}")
        print("🖨️  Abra o arquivo no navegador e use Ctrl+P para imprimir como PDF A4")
    else:
        print("❌ Falha ao gerar flyer")
        sys.exit(1)

# Exemplo de uso para teste direto
if __name__ == "__main__":
    # Verificar se existe JSON no servidor
    print("🔍 Verificando se existe JSON no servidor...")
    
    if os.path.exists(JSON_FILE_PATH):
        print("✅ JSON encontrado, gerando flyer...")
        main()
    else:
        print("❌ Nenhum JSON encontrado no servidor")
        print("💡 Execute o processamento primeiro para gerar o summary.json")
        print(f"📍 Caminho procurado: {JSON_FILE_PATH}")
        
        # Verificar estrutura de diretórios
        print("\n🔍 Estrutura de diretórios:")
        print(f"BASE_DIR: {BASE_DIR}")
        print(f"SERVER_DIR: {SERVER_DIR}")
        print(f"SCRAPER_OUTPUT_DIR: {SCRAPER_OUTPUT_DIR}")
        print(f"Existe SERVER_DIR: {os.path.exists(SERVER_DIR)}")
        print(f"Existe SCRAPER_OUTPUT_DIR: {os.path.exists(SCRAPER_OUTPUT_DIR)}")
        
        if os.path.exists(SCRAPER_OUTPUT_DIR):
            print(f"Arquivos em output: {os.listdir(SCRAPER_OUTPUT_DIR)}")
        
        # Criar dados de exemplo para teste
        exemplo_json = {
            "nome_do_produto": "Sistema Inteligente de Gestão Energética",
            "tipo_do_produto": "Software de Otimização Energética",
            "descricao_do_produto": "Sistema inovador que utiliza inteligência artificial para otimizar o consumo de energia em edifícios comerciais, reduzindo custos em até 40% através de algoritmos preditivos e automação inteligente.",
            "vantagens_do_produto": [
                "Redução de até 40% nos custos energéticos",
                "Monitoramento em tempo real do consumo",
                "Alertas inteligentes de anomalias",
                "Relatórios detalhados de performance",
                "Integração com sistemas existentes"
            ],
            "numero_da_patente": "BR102023000001-5",
            "supervisores_contato": [
                {
                    "nome": "Dr. Ana Silva",
                    "email": "ana.silva@empresa.com",
                    "telefone": "(11) 99999-1234"
                },
                {
                    "nome": "Eng. Carlos Santos",
                    "email": "carlos.santos@empresa.com", 
                    "telefone": "(11) 99999-5678"
                }
            ],
            "tags_relacionadas_ao_produto": [
                "energia sustentável",
                "IA aplicada",
                "eficiência energética",
                "smart buildings",
                "tecnologia verde"
            ]
        }
        
        print("\n📝 Gerando flyer de exemplo...")
        create_flyer_html(exemplo_json, "flyer_exemplo.html")