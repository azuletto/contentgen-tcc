#!/usr/bin/env python3
"""
Instalador do ContentGen - Chromium/Chrome
"""

import subprocess
import sys
import os
import platform
import webbrowser
import requests
import zipfile
import io
import shutil
from pathlib import Path

class ContentGenInstaller:
    def __init__(self):
        self.system = platform.system().lower()
        self.python_dependencies = [
            "selenium", "flask", "flask-cors", 
            "python-dotenv", "requests", "reportlab", "groq"
        ]
        self.chromedriver_dir = Path("./chromedriver")

    def show_legal_notice(self):
        print("""
╔════════════════════════════════════════════════════════════════════╗
║ IMPORTANTE: AVISO LEGAL - INSTALAÇÃO DE NAVEGADOR E DEPENDÊNCIAS   ║
╚════════════════════════════════════════════════════════════════════╝
? O ContentGen requer um navegador baseado em Chromium para funcionar corretamente,
  além das dependências Python e do ChromeDriver.
? As políticas de privacidade e termos de uso do ChromeDriver não permitem a
  redistribuição direta do software.
? Portanto, o instalador tentará instalar o ChromeDriver automaticamente da
  fonte oficial.
? O mesmo vale para o navegador Chromium/Chrome.
======================================================================
• Chromium: Open source - instalação automática
• Chrome: Proprietário - instalação manual (caso necessário)
• Ambos funcionam com ChromeDriver, que será instalado junto das dependências.
! Ao continuar, você concorda com os termos de instalação.
======================================================================
""")

        return input("\nContinuar? (S/N): ").lower() in ['s', 'sim', 'y', 'yes']

    def run_command(self, command, description):
        print(f"🔧 {description}...")
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"✅ {description}")
                return True
            else:
                return False
        except:
            return False

    def install_python_dependencies(self):
        print("\n📦 Instalando dependências Python...")
        success_count = 0
        for dep in self.python_dependencies:
            if self.run_command(f'pip install "{dep}"', dep):
                success_count += 1
        return success_count == len(self.python_dependencies)

    def download_chromedriver(self, version="latest"):
        """Baixa e instala o ChromeDriver"""
        print(f"\n🚗 INSTALANDO CHROMEDRIVER")
        
        # Cria diretório
        self.chromedriver_dir.mkdir(parents=True, exist_ok=True)
        
        # Determina plataforma
        if self.system == "windows":
            platform_key = "win64"
            driver_name = "chromedriver.exe"
        elif self.system == "darwin":
            platform_key = "mac-x64"
            driver_name = "chromedriver"
        else:
            platform_key = "linux64"
            driver_name = "chromedriver"

        # Obtém URL de download
        if version != "latest":
            url = f"https://storage.googleapis.com/chrome-for-testing-public/{version}/{platform_key}/chromedriver-{platform_key}.zip"
        else:
            latest_url = "https://googlechromelabs.github.io/chrome-for-testing/known-good-versions-with-downloads.json"
            data = requests.get(latest_url).json()
            version = data["versions"][-1]["version"]
            url = f"https://storage.googleapis.com/chrome-for-testing-public/{version}/{platform_key}/chromedriver-{platform_key}.zip"

        print(f"📦 Baixando ChromeDriver {version} de:\n{url}")

        try:
            # Download
            r = requests.get(url)
            r.raise_for_status()

            # Extrai
            with zipfile.ZipFile(io.BytesIO(r.content)) as zip_ref:
                zip_ref.extractall(self.chromedriver_dir)

            # Move para local correto
            src = self.chromedriver_dir / f"chromedriver-{platform_key}" / driver_name
            dst = self.chromedriver_dir / driver_name
            
            if src.exists():
                shutil.move(str(src), str(dst))
                
                # Remove pasta temporária
                shutil.rmtree(self.chromedriver_dir / f"chromedriver-{platform_key}", ignore_errors=True)
                
                # Define permissões no Unix
                if self.system != "windows":
                    dst.chmod(0o755)
                
                print(f"✅ ChromeDriver {version} instalado em: {dst}")
                return True
            else:
                print(f"❌ ChromeDriver não encontrado em: {src}")
                return False
                
        except Exception as e:
            print(f"❌ Erro ao instalar ChromeDriver: {e}")
            return False

    def ask_chromedriver_option(self):
        """Pergunta sobre instalação do ChromeDriver"""
        print("\n🚗 INSTALAÇÃO DO CHROMEDRIVER")
        print("1. Instalar versão 141.0.7390.122 (compatível com Chromium)")
        print("2. Instalar versão mais recente (para Google Chrome)")
        print("3. Pular instalação (já tenho instalado)")
        
        choice = input("\nEscolha (1-3): ").strip()
        
        if choice == "1":
            return self.download_chromedriver("141.0.7390.122")
        elif choice == "2":
            return self.download_chromedriver("latest")
        elif choice == "3":
            print("✅ ChromeDriver configurado")
            return True
        else:
            print("❌ Opção inválida")
            return False

    def install_chromium_windows(self):
        if self.run_command('winget install eloston.ungoogled-chromium -s winget --accept-package-agreements', "Chromium via winget"):
            return True
        return False

    def install_chromium_linux(self):
        commands = [
            "apt-get install chromium-browser -y",
            "yum install chromium -y", 
            "dnf install chromium -y",
            "pacman -S chromium --noconfirm",
            "zypper install chromium -y",
            "snap install chromium"
        ]
        for cmd in commands:
            if self.run_command(cmd, "Chromium"):
                return True
        return False

    def install_chromium_macos(self):
        if self.run_command("brew install chromium", "Chromium via Homebrew"):
            return True
        if self.run_command("port install chromium", "Chromium via MacPorts"):
            return True
        return False

    def ask_navigation_option(self):
        print("\n🌐 OPÇÕES DE NAVEGADOR:")
        print("1. Instalar Chromium automaticamente (recomendado)")
        print("2. Instalar Chrome manualmente")
        print("3. Já tenho navegador instalado")
        
        choice = input("\nEscolha (1-3): ").strip()
        return choice

    def install(self):
        if not self.show_legal_notice():
            return

        # 1. Instala dependências Python
        python_ok = self.install_python_dependencies()
        
        # 2. Pergunta sobre navegador
        option = self.ask_navigation_option()
        
        if option == "1":
            print("\n🔓 Instalando Chromium...")
            if self.system == "windows":
                success = self.install_chromium_windows()
            elif self.system == "linux":
                success = self.install_chromium_linux()
            elif self.system == "darwin":
                success = self.install_chromium_macos()
            else:
                success = False
                
            if not success:
                print("❌ Chromium não instalado automaticamente")
                print("🌐 Abrindo site do Chrome...")
                webbrowser.open("https://www.google.com/chrome/")
                input("Pressione Enter após instalar o Chrome...")
                
        elif option == "2":
            print("🌐 Abrindo site do Chrome...")
            webbrowser.open("https://www.google.com/chrome/")
            input("Pressione Enter após instalar o Chrome...")
            
        elif option == "3":
            print("✅ Navegador configurado")
            
        else:
            print("❌ Opção inválida")

        # 3. Pergunta sobre ChromeDriver
        self.ask_chromedriver_option()

        print("\n🎯 Instalação concluída!")
        print("Comandos:")
        print("• python ./main.py")
        print("• python ./testes.py")

def main():
    try:
        installer = ContentGenInstaller()
        installer.install()
    except KeyboardInterrupt:
        print("\nCancelado")

if __name__ == "__main__":
    main()