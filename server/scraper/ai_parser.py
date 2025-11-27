import os
import json
import re
import sys
import traceback
from dotenv import load_dotenv
from groq import Groq
from pathlib import Path

# Carregar variáveis de ambiente
load_dotenv()

# Configurar encoding para Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

class ParserError(Exception):
    """Exceção base para erros do parser"""
    pass

class HTMLFileNotFoundError(ParserError):
    pass

class HTMLReadError(ParserError):
    pass

class APIKeyNotFoundError(ParserError):
    pass

class GroqClientError(ParserError):
    pass

class APIRequestError(ParserError):
    pass

class InvalidJSONResponseError(ParserError):
    pass

class JSONSaveError(ParserError):
    pass


class GroqParser:
    def __init__(self, html_file_path=None, output_json_path=None):
        """Inicializa caminhos e prepara ambiente"""
        try:
            # Define os caminhos baseados na estrutura real
            current_dir = Path(__file__).parent
            
            # Caminho padrão para o HTML (dentro da pasta scraper/output/)
            default_html_path = current_dir / "output" / "rendered_page.html"
            default_json_path = current_dir / "output" / "summary.json"
            
            self.html_file_path = Path(html_file_path) if html_file_path else default_html_path
            self.output_json_path = Path(output_json_path) if output_json_path else default_json_path
            
            # Garante que o diretório de output existe
            self.output_json_path.parent.mkdir(parents=True, exist_ok=True)
            
            print(f"DEBUG: HTML path: {self.html_file_path}", file=sys.stderr)
            print(f"DEBUG: JSON path: {self.output_json_path}", file=sys.stderr)
            print(f"DEBUG: HTML file exists: {self.html_file_path.exists()}", file=sys.stderr)
            
        except Exception as e:
            print(f"ERROR in init: {e}", file=sys.stderr)
            raise

    # -------------------------
    # 🔹 Ler HTML
    # -------------------------
    def read_html_content(self) -> str:
        try:
            print(f"DEBUG: Reading HTML from: {self.html_file_path}", file=sys.stderr)
            
            if not self.html_file_path.exists():
                raise HTMLFileNotFoundError(f"Arquivo HTML não encontrado: {self.html_file_path}")

            with open(self.html_file_path, "r", encoding="utf-8") as file:
                html_content = file.read()

            print(f"DEBUG: HTML size: {len(html_content)} characters", file=sys.stderr)
            
            if not html_content or len(html_content.strip()) < 100:
                raise HTMLReadError("Arquivo HTML está vazio ou contém pouco conteúdo")

            return html_content

        except Exception as e:
            print(f"ERROR reading HTML: {e}", file=sys.stderr)
            raise

    # -------------------------
    # 🔹 Cliente Groq
    # -------------------------
    def get_groq_client(self) -> Groq:
        try:
            api_key = os.getenv("GROQ_API_KEY")
            if not api_key:
                api_key = os.getenv("API_KEY")
                
            print(f"DEBUG: API Key found: {bool(api_key)}", file=sys.stderr)
            
            if not api_key:
                raise APIKeyNotFoundError("Chave de API GROQ_API_KEY não encontrada no arquivo .env")
            
            return Groq(api_key=api_key)
            
        except Exception as e:
            print(f"ERROR creating Groq client: {e}", file=sys.stderr)
            raise

    # -------------------------
    # 🔹 Chamada à API
    # -------------------------
    def call_groq_api(self, client: Groq, html_content: str) -> str:
        try:
            print("DEBUG: Calling Groq API...", file=sys.stderr)
            
            # Limitar o tamanho do HTML para evitar exceder tokens
            if len(html_content) > 8000:
                html_content = html_content[:8000] + "... [conteúdo truncado]"
            
            completion = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Você é um assistente altamente especializado em extração e análise semântica de HTML voltado para aplicações comerciais. "
                            "Sua tarefa é compreender profundamente o conteúdo do HTML fornecido, identificar e interpretar as seções relevantes, "
                            "limpar completamente as tags e formatações, e então gerar um texto rico, detalhado e coerente para cada campo especificado. "
                            "Seu objetivo é capturar o máximo de contexto, nuances e informações úteis possíveis do HTML, "
                            "mantendo fidelidade às informações originais e sem adicionar fatos não comprovados. "
                            "Priorize clareza, completude e consistência textual nos campos descritivos. "
                            "Caso algum campo não possa ser determinado, use o valor null. "
                            "Respeite estritamente o formato e os nomes dos campos especificados abaixo. "
                            "Verifique toda a página HTML para garantir que nenhuma informação relevante seja perdida.\n"
                            "Gere *APENAS* um objeto JSON válido, em português, com os seguintes campos:\n\n"
                            "- nome_do_produto (string|null)\n"
                            "- tipo_do_produto (string|null)\n"
                            "- descricao_do_produto (string|null)\n"
                            "- vantagens_do_produto (array de strings)\n"
                            "- numero_da_patente (string|null) -> ou INPI ou qualquer identificador serial\n"
                            "- supervisores_contato (array de objetos)\n"
                            "- tags_relacionadas_ao_produto (array de strings)\n\n"
                            "Cada campo deve conter informações completas e bem estruturadas — especialmente 'descricao_do_produto' e 'vantagens_do_produto', "
                            "que devem ser extensas, informativas e comerciais, com linguagem natural e fluida. "
                            "Evite respostas curtas ou genéricas. "
                            "Sua saída final deve conter SOMENTE o objeto JSON, sem texto adicional, explicações ou comentários."
                        )

                    },
                    {
                        "role": "user",
                        "content": html_content[:8000]  # Limitar conteúdo
                    }
                ],
                temperature=0.3,
                max_completion_tokens=1500,
                top_p=1,
                stream=False,
            )

            response_text = completion.choices[0].message.content.strip()
            if not response_text:
                raise APIRequestError("Resposta vazia da API")
            
            print(f"DEBUG: API response received: {len(response_text)} characters", file=sys.stderr)
            return response_text

        except Exception as e:
            print(f"ERROR in API call: {e}", file=sys.stderr)
            raise

    # -------------------------
    # 🔹 Limpeza e validação
    # -------------------------
    def clean_json_response(self, response_text: str) -> str:
        try:
            # Remover markdown code blocks se existirem
            response_text = re.sub(r"^```json\s*", "", response_text, flags=re.IGNORECASE)
            response_text = re.sub(r"\s*```$", "", response_text)
            return response_text.strip()
        except Exception as e:
            print(f"ERROR cleaning JSON: {e}", file=sys.stderr)
            return response_text.strip()

    def validate_and_save_json(self, json_text: str):
        try:
            print("DEBUG: Validating and saving JSON...", file=sys.stderr)
            summary_data = json.loads(json_text)
            
            # Campos obrigatórios
            required_fields = [
                "nome_do_produto",
                "tipo_do_produto", 
                "descricao_do_produto",
                "vantagens_do_produto",
                "tags_relacionadas_ao_produto"
            ]

            # Verificar campos faltantes
            missing = [f for f in required_fields if f not in summary_data]
            if missing:
                print(f"DEBUG: Missing fields: {missing}", file=sys.stderr)
                # Em vez de falhar, adiciona os campos faltantes com valores padrão
                for field in missing:
                    if field.endswith("_array"):
                        summary_data[field] = []
                    else:
                        summary_data[field] = None

            print(f"DEBUG: Saving JSON to: {self.output_json_path}", file=sys.stderr)
            with open(self.output_json_path, "w", encoding="utf-8") as f:
                json.dump(summary_data, f, indent=2, ensure_ascii=False)

            if not self.output_json_path.exists():
                raise JSONSaveError("Falha ao criar arquivo JSON")
                
            print("DEBUG: JSON saved successfully", file=sys.stderr)

        except json.JSONDecodeError as e:
            print(f"ERROR: Invalid JSON: {e}", file=sys.stderr)
            # Salvar resposta bruta para debug
            debug_path = self.output_json_path.parent / "debug_raw_response.txt"
            with open(debug_path, "w", encoding="utf-8") as f:
                f.write(json_text)
            raise InvalidJSONResponseError(f"Resposta não é um JSON válido: {str(e)}")
        except Exception as e:
            print(f"ERROR saving JSON: {e}", file=sys.stderr)
            raise

    # -------------------------
    # 🔹 Pipeline principal
    # -------------------------
    def process_html_with_ai(self) -> str:
        try:
            print("DEBUG: Starting HTML processing...", file=sys.stderr)
            html_content = self.read_html_content()
            client = self.get_groq_client()
            response_text = self.call_groq_api(client, html_content)
            clean_json = self.clean_json_response(response_text)
            self.validate_and_save_json(clean_json)
            return f"SUCCESS: Resumo gerado em: {self.output_json_path}"
        except Exception as e:
            print(f"ERROR in processing: {e}", file=sys.stderr)
            print(f"TRACEBACK: {traceback.format_exc()}", file=sys.stderr)
            raise


# -------------------------
# 🔹 Execução direta
# -------------------------
def process_html_with_ai():
    parser = GroqParser()
    return parser.process_html_with_ai()


if __name__ == "__main__":
    try:
        print("DEBUG: Parser started", file=sys.stderr)
        result = process_html_with_ai()
        print(result)
        sys.exit(0)
    except Exception as e:
        error_msg = f"ERROR: {str(e)}"
        print(error_msg, file=sys.stderr)
        print(f"TRACEBACK: {traceback.format_exc()}", file=sys.stderr)
        sys.exit(1)