// Configurações da API
const API_BASE_URL = 'http://127.0.0.1:5000';

// Estado da aplicação
let currentData = null;
let processingInProgress = false;

// 🔥 SISTEMA DE ESTADO MELHORADO
let appState = {
    processingInProgress: false,
    currentData: null,
    lastProcessedUrl: null,
    processingPhase: 'idle', // 'idle', 'extraction', 'parsing', 'complete'
    forceDisabled: false
};

// 🔥 CONTROLE DO HEADER EXPANSÍVEL - VARIÁVEL GLOBAL CORRETA
let isHeaderExpanded = false;

// Elementos da UI
let settingsBtn, closeSidebar, sidebar, overlay, apiKeyInput, toggleVisibility, saveApiKeyBtn, apiKeyStatus;
let urlInput, processBtn, processStatus, resultsContainer;
let viewJsonBtn, generateFlyerBtn, exportBtn, clearBtn;
let jsonModal, jsonContent, closeJsonModal, closeJsonBtn, copyJsonBtn;
let toggleHeaderBtn; // 🔥 NOVO: Botão único do header

// Inicializar elementos quando o DOM estiver carregado
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 ContentGen inicializando...');
    initializeElements();
    initializeHeader();
    loadCurrentApiKey();
    setupEventListeners();
    console.log('✅ Aplicação inicializada com sucesso');
});

function initializeElements() {
    // Elementos existentes
    settingsBtn = document.getElementById('settings-btn');
    closeSidebar = document.getElementById('close-sidebar');
    sidebar = document.getElementById('sidebar');
    overlay = document.getElementById('overlay');
    apiKeyInput = document.getElementById('api-key');
    toggleVisibility = document.getElementById('toggle-visibility');
    saveApiKeyBtn = document.getElementById('save-api-key');
    apiKeyStatus = document.getElementById('api-key-status');
    
    // 🔥 NOVO: Botão único do header
    toggleHeaderBtn = document.getElementById('toggle-header-btn');
    
    // Novos elementos
    urlInput = document.getElementById('url-input');
    processBtn = document.getElementById('process-btn');
    processStatus = document.getElementById('process-status');
    resultsContainer = document.getElementById('results-container');
    
    // Botões de ação
    viewJsonBtn = document.getElementById('view-json-btn');
    generateFlyerBtn = document.getElementById('generate-flyer-btn');
    exportBtn = document.getElementById('export-btn');
    clearBtn = document.getElementById('clear-btn');
    
    // Modal JSON
    jsonModal = document.getElementById('json-modal');
    jsonContent = document.getElementById('json-content');
    closeJsonModal = document.getElementById('close-json-modal');
    closeJsonBtn = document.getElementById('close-json-btn');
    copyJsonBtn = document.getElementById('copy-json-btn');
    
    console.log('✅ Elementos da UI inicializados');
}

function setupEventListeners() {
    // Eventos existentes
    if (settingsBtn) {
        settingsBtn.addEventListener('click', () => {
            sidebar.classList.add('active');
            overlay.classList.add('active');
            loadCurrentApiKey();
        });
    }

    if (closeSidebar) {
        closeSidebar.addEventListener('click', closeSettings);
    }

    if (overlay) {
        overlay.addEventListener('click', closeAllModals);
    }

    if (toggleVisibility && apiKeyInput) {
        toggleVisibility.addEventListener('click', () => {
            const type = apiKeyInput.type === 'password' ? 'text' : 'password';
            apiKeyInput.type = type;
            
            const icon = toggleVisibility.querySelector('.material-symbols-outlined');
            if (icon) {
                icon.textContent = type === 'password' ? 'visibility' : 'visibility_off';
            }
        });
    }

    if (saveApiKeyBtn) {
        saveApiKeyBtn.addEventListener('click', saveApiKey);
    }

    // 🔥 ATUALIZADO: Evento do botão do header
    if (toggleHeaderBtn) {
        toggleHeaderBtn.addEventListener('click', toggleHeader);
    }

    // Novos eventos
    if (processBtn && urlInput) {
        processBtn.addEventListener('click', function(e) {
            console.log('🖱️ Botão processar clicado');
            processUrl(e);
        });
        
        urlInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                console.log('⌨️ Enter pressionado no input');
                e.preventDefault();
                processUrl(e);
            }
        });
    }

    if (viewJsonBtn) {
        viewJsonBtn.addEventListener('click', showJsonModal);
    }

    if (generateFlyerBtn) {
        generateFlyerBtn.addEventListener('click', generateFlyer);
    }

    if (exportBtn) {
        exportBtn.addEventListener('click', exportData);
    }

    if (clearBtn) {
        clearBtn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            console.log('🧹 Botão limpar clicado');
            clearAll();
        });
    }

    // Eventos do modal
    if (closeJsonModal) {
        closeJsonModal.addEventListener('click', closeJsonModalHandler);
    }

    if (closeJsonBtn) {
        closeJsonBtn.addEventListener('click', closeJsonModalHandler);
    }

    if (copyJsonBtn) {
        copyJsonBtn.addEventListener('click', copyJsonToClipboard);
    }

    // Fechar com ESC
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeAllModals();
            if (isHeaderExpanded) {
                collapseHeader();
            }
        }
    });
}

// =============================== //
// 🎯 CONTROLE DO HEADER EXPANSÍVEL - CORRIGIDO
// =============================== //

function initializeHeader() {
    const headerExpandedElement = document.getElementById('header-expanded');
    
    console.log('🔧 Inicializando header corrigido...', {
        toggleHeaderBtn: !!toggleHeaderBtn,
        headerExpandedElement: !!headerExpandedElement
    });
    
    // Fechar header expandido ao clicar fora (em telas grandes)
    document.addEventListener('click', (e) => {
        if (isHeaderExpanded && 
            !e.target.closest('#header-expanded') && 
            !e.target.closest('#toggle-header-btn') &&
            window.innerWidth >= 768) {
            collapseHeader();
        }
    });

    // Fechar header ao rolar a página
    window.addEventListener('scroll', () => {
        if (isHeaderExpanded && window.scrollY > 100) {
            collapseHeader();
        }
    });
}

// 🔥 NOVA FUNÇÃO: Alternar entre expandir e recolher
function toggleHeader() {
    if (isHeaderExpanded) {
        collapseHeader();
    } else {
        expandHeader();
    }
}

function expandHeader() {
    const headerExpandedElement = document.getElementById('header-expanded');
    const mainHeader = document.getElementById('main-header');
    
    console.log('📤 Expandindo header...', {
        headerExpandedElement: !!headerExpandedElement,
        mainHeader: !!mainHeader
    });
    
    if (headerExpandedElement && mainHeader) {
        headerExpandedElement.classList.add('active');
        mainHeader.classList.add('header-expanded-active');
        isHeaderExpanded = true;
        
        // 🔥 ATUALIZADO: Mudar ícone para "recolher"
        if (toggleHeaderBtn) {
            const icon = toggleHeaderBtn.querySelector('.material-symbols-outlined');
            if (icon) {
                icon.textContent = 'expand_less';
            }
        }
        
        // Focar no input quando expandir
        setTimeout(() => {
            const urlInput = document.getElementById('url-input');
            if (urlInput) {
                urlInput.focus();
                console.log('🎯 Input focado após expandir header');
            }
        }, 300);
        
        console.log('✅ Header expandido com sucesso');
    } else {
        console.error('❌ Elementos do header não encontrados');
    }
}

function collapseHeader() {
    const headerExpandedElement = document.getElementById('header-expanded');
    const mainHeader = document.getElementById('main-header');
    
    console.log('📥 Recolhendo header...');
    
    if (headerExpandedElement && mainHeader) {
        headerExpandedElement.classList.remove('active');
        mainHeader.classList.remove('header-expanded-active');
        isHeaderExpanded = false;
        
        // 🔥 ATUALIZADO: Mudar ícone para "expandir"
        if (toggleHeaderBtn) {
            const icon = toggleHeaderBtn.querySelector('.material-symbols-outlined');
            if (icon) {
                icon.textContent = 'expand_more';
            }
        }
        
        console.log('✅ Header recolhido com sucesso');
    }
}

function focusUrlInput() {
    console.log('🎯 Focando no input de URL...');
    
    // Se header não está expandido, expande primeiro
    if (!isHeaderExpanded) {
        expandHeader();
    }
    
    setTimeout(() => {
        const urlInput = document.getElementById('url-input');
        if (urlInput) {
            urlInput.focus();
            urlInput.select();
            console.log('✅ Input focado e selecionado');
        }
    }, 300);
}

// =============================== //
// 🚀 FLUXO DE PROCESSAMENTO      //
// =============================== //

async function processUrl(e) {
    // 🔥 IMPEDIR RECARREGAMENTO DA PÁGINA
    if (e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    console.log('🚀 INICIANDO PROCESSAMENTO...');
    
    if (appState.processingInProgress) {
        showNotification('Já existe um processamento em andamento', 'error');
        return;
    }

    const url = urlInput.value.trim();
    if (!url) {
        showNotification('Por favor, insira uma URL válida', 'error');
        return;
    }

    if (!isValidUrl(url)) {
        showNotification('URL inválida. Use o formato: https://exemplo.com', 'error');
        return;
    }

    // 🔥 RESETAR ESTADO COMPLETAMENTE
    resetAppState();
    appState.processingInProgress = true;
    appState.lastProcessedUrl = url;
    appState.processingPhase = 'extraction';
    
    updateProcessButton(false);
    enableActionButtons(false); // 🔥 DESABILITAR BOTÕES IMEDIATAMENTE
    
    try {
        updateProcessStatus('extraction', 'processing', 'Extraindo conteúdo da URL...');
        
        console.log('📤 Enviando requisição para /process...');
        const processResponse = await fetch(`${API_BASE_URL}/process`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ 
                url: url,
                output_type: 'flyer'
            })
        });

        if (!processResponse.ok) {
            const errorText = await processResponse.text();
            throw new Error(`Erro ao iniciar processamento: ${errorText}`);
        }

        const responseData = await processResponse.json();
        console.log('✅ Processamento iniciado no servidor:', responseData);
        
        showNotification('Processamento iniciado! Acompanhe o progresso abaixo.', 'success');
        
        // Monitorar progresso
        await monitorProcessing(url);
        
    } catch (error) {
        console.error('❌ Erro no processamento:', error);
        updateProcessStatus('extraction', 'error', `Erro: ${error.message}`);
        showNotification('Erro no processamento. Verifique a URL e tente novamente.', 'error');
        resetAppState();
        updateProcessButton(true);
    }
}

async function monitorProcessing(url) {
    let attempts = 0;
    const maxAttempts = 80;
    
    console.log('🔍 INICIANDO MONITORAMENTO DO PROCESSAMENTO...');
    
    const checkInterval = setInterval(async () => {
        attempts++;
        
        try {
            console.log(`🔍 Verificando status (tentativa ${attempts}/${maxAttempts})...`);
            
            const statusResponse = await fetch(`${API_BASE_URL}/process-status`);
            
            if (!statusResponse.ok) {
                throw new Error(`HTTP ${statusResponse.status}: ${await statusResponse.text()}`);
            }
            
            const statusData = await statusResponse.json();
            const status = statusData.status;
            const files = status?.files || {};
            
            console.log('📊 Status detalhado:', {
                phase: appState.processingPhase,
                in_progress: status.in_progress,
                current_step: status.current_step,
                html_exists: files.html_exists,
                json_exists: files.json_exists,
                json_size: files.json_size
            });
            
            // 🔥 DETECTAR MUDANÇA DE FASE
            if (status.current_step === 'processando_ia' && appState.processingPhase === 'extraction') {
                console.log('🔄 FASE ALTERADA: Extração → Parser IA');
                appState.processingPhase = 'parsing';
                updateProcessStatus('extraction', 'processing', 'Processando com IA...');
                
                // 🔥 MANTER BOTÕES DESABILITADOS DURANTE O PARSING
                enableActionButtons(false);
            }
            
            // 🔥 CONDIÇÃO DE SUCESSO MAIS ROBUSTA
            const isJsonReady = files.json_exists && files.json_size > 200;
            const isProcessingComplete = !status.in_progress && !status.last_error;
            
            if (isJsonReady && isProcessingComplete) {
                console.log('✅ PROCESSAMENTO COMPLETO COM SUCESSO!');
                updateProcessStatus('extraction', 'success', 'Conteúdo processado com sucesso!');
                
                clearInterval(checkInterval);
                resetAppState();
                appState.processingPhase = 'complete';
                updateProcessButton(true);
                
                // Pequeno delay para garantir estabilidade
                setTimeout(async () => {
                    await fetchProcessedData();
                }, 1500);
                return;
            }
            
            // 🔥 ATUALIZAR STATUS BASEADO NA FASE ATUAL
            if (status.in_progress) {
                const statusMessage = getStatusMessage(status.current_step);
                updateProcessStatus('extraction', 'processing', statusMessage);
            } 
            // 🔥 SE HOUVE ERRO
            else if (status.last_error) {
                console.error('❌ Erro no processamento:', status.last_error);
                updateProcessStatus('extraction', 'error', `Erro: ${status.last_error}`);
                clearInterval(checkInterval);
                resetAppState();
                updateProcessButton(true);
                showNotification(`Erro: ${status.last_error}`, 'error');
            }
            
            // 🔥 TIMEOUT COM VERIFICAÇÃO FINAL
            if (attempts >= maxAttempts) {
                console.warn('⏰ Timeout excedido');
                
                // Verificação final
                const finalCheck = await fetch(`${API_BASE_URL}/process-status`);
                if (finalCheck.ok) {
                    const finalStatus = await finalCheck.json();
                    const finalFiles = finalStatus.status?.files || {};
                    
                    if (finalFiles.json_exists && finalFiles.json_size > 200) {
                        console.log('🎯 Dados encontrados no último momento!');
                        await fetchProcessedData();
                    } else {
                        showNotification('Processamento não concluído a tempo', 'error');
                    }
                }
                
                clearInterval(checkInterval);
                resetAppState();
                updateProcessButton(true);
            }
            
        } catch (error) {
            console.error('❌ Erro ao verificar status:', error);
            
            if (attempts >= maxAttempts) {
                console.error('🔴 Máximo de tentativas com erro');
                clearInterval(checkInterval);
                resetAppState();
                updateProcessButton(true);
                showNotification('Erro de comunicação', 'error');
            }
        }
    }, 3000);
}

// 🔥 MENSAGENS DE STATUS POR FASE
function getStatusMessage(step) {
    const messages = {
        'iniciando': 'Iniciando processamento...',
        'extraindo_html': 'Extraindo conteúdo da página...',
        'processando_ia': 'Processando com inteligência artificial...',
        'concluido': 'Finalizando...'
    };
    return messages[step] || `Processando... ${step}`;
}

async function fetchProcessedData(forceRefresh = true) {
    try {
        console.log('📥 Buscando dados processados...');
        
        // 🔥 FORÇAR ATUALIZAÇÃO DO CACHE
        const url = `${API_BASE_URL}/get-json?t=${Date.now()}`;
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${await response.text()}`);
        }
        
        const data = await response.json();
        console.log('📦 Dados recebidos:', data);
        
        if (data && data.data) {
            currentData = data.data;
            appState.currentData = data.data;
            console.log('✅ Dados atualizados:', Object.keys(currentData));
            displayResults(currentData);
            enableActionButtons(true);
            showNotification('Dados processados com sucesso!', 'success');
            
            // 🔥 VERIFICAR SE OS DADOS SÃO REALMENTE NOVOS
            await verifyFreshData();
        } else {
            throw new Error('Estrutura de dados inválida');
        }
    } catch (error) {
        console.error('❌ Erro ao buscar dados:', error);
        showNotification('Erro ao carregar dados: ' + error.message, 'error');
        enableActionButtons(true); // Liberar botões mesmo com erro
    }
}

// 🔥 VERIFICAR SE OS DADOS SÃO RECENTES
async function verifyFreshData() {
    try {
        const debugResponse = await fetch(`${API_BASE_URL}/debug-json`);
        const debugInfo = await debugResponse.json();
        
        console.log('🔍 Verificando frescor dos dados:', {
            json_size: debugInfo.json_size,
            processing_status: debugInfo.processing_status
        });
        
        // Se o JSON é muito pequeno, provavelmente é cache antigo
        if (debugInfo.json_size < 200) {
            console.warn('⚠️ JSON muito pequeno, possivelmente antigo');
            showNotification('Dados podem estar desatualizados', 'warning');
        }
    } catch (e) {
        console.error('Erro na verificação:', e);
    }
}

function displayResults(data) {
    if (!data || Object.keys(data).length === 0) {
        resultsContainer.innerHTML = `
            <div class="empty-state">
                <span class="material-symbols-outlined">warning</span>
                <p>Nenhum dado encontrado</p>
                <small>O processamento pode não ter retornado dados válidos</small>
            </div>
        `;
        return;
    }
    
    const title = data.titulo || data.title || 'Conteúdo Extraído';
    const description = data.descricao || data.description || 'Sem descrição disponível';
    
    resultsContainer.innerHTML = `
        <div class="result-card">
            <h3>${title}</h3>
            <p class="result-description">${description}</p>
            <div class="result-meta">
                <span class="material-symbols-outlined">check_circle</span>
                <span>Processado com sucesso</span>
            </div>
        </div>
    `;
}

// =============================== //
// 🎯 AÇÕES DISPONÍVEIS           //
// =============================== //

function showJsonModal() {
    if (!currentData) {
        showNotification('Nenhum dado disponível para visualizar', 'error');
        return;
    }
    
    jsonContent.textContent = JSON.stringify(currentData, null, 2);
    jsonModal.classList.add('active');
    overlay.classList.add('active');
}

function closeJsonModalHandler() {
    jsonModal.classList.remove('active');
    overlay.classList.remove('active');
}

function copyJsonToClipboard() {
    if (!currentData) return;
    
    const jsonString = JSON.stringify(currentData, null, 2);
    navigator.clipboard.writeText(jsonString).then(() => {
        showNotification('JSON copiado para a área de transferência!', 'success');
    }).catch(() => {
        showNotification('Erro ao copiar JSON', 'error');
    });
}

async function generateFlyer() {
    if (!currentData) {
        showNotification('Nenhum dado disponível para gerar flyer', 'error');
        return;
    }
    
    try {
        showNotification('Gerando flyer...', 'info');
        
        const response = await fetch(`${API_BASE_URL}/gerar-html`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ 
                dados: currentData
            })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('Flyer gerado com sucesso!', 'success');
        } else {
            throw new Error(data.error || 'Erro ao gerar flyer');
        }

    } catch (error) {
        console.error('Erro ao gerar flyer:', error);
        showNotification(`Erro ao gerar flyer: ${error.message}`, 'error');
    }
}

function exportData() {
    if (!currentData) {
        showNotification('Nenhum dado disponível para exportar', 'error');
        return;
    }
    
    const dataStr = JSON.stringify(currentData, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `contentgen-${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    
    showNotification('Dados exportados com sucesso!', 'success');
}

function clearAll() {
    // Confirmar antes de limpar
    if (currentData && !confirm('Tem certeza que deseja limpar todos os dados?')) {
        return;
    }
    
    console.log('🧹 Executando limpeza...');
    
    urlInput.value = '';
    currentData = null;
    processingInProgress = false;
    resetAppState();
    
    resultsContainer.innerHTML = `
        <div class="empty-state">
            <span class="material-symbols-outlined">search</span>
            <p>Nenhum conteúdo processado ainda</p>
            <small>Insira uma URL acima para começar</small>
        </div>
    `;
    
    updateProcessStatus('extraction', 'idle', 'Aguardando URL...');
    enableActionButtons(false);
    updateProcessButton(true);
    
    showNotification('Todos os dados foram limpos', 'info');
    console.log('✅ Limpeza concluída');
}

// 🔥 FUNÇÃO PARA RESETAR ESTADO
function resetAppState() {
    appState = {
        processingInProgress: false,
        currentData: null,
        lastProcessedUrl: null,
        processingPhase: 'idle',
        forceDisabled: false
    };
    console.log('🔄 Estado do app resetado');
}

// =============================== //
// 🛠️ FUNÇÕES AUXILIARES         //
// =============================== //

function updateProcessStatus(type, status, message) {
    const statusElement = document.getElementById(`${type}-status`);
    if (!statusElement) return;
    
    statusElement.className = `status-item status-${status}`;
    statusElement.querySelector('.status-text').textContent = message;
}

function updateProcessButton(enabled) {
    if (!processBtn) return;
    
    processBtn.disabled = !enabled;
    if (enabled) {
        processBtn.innerHTML = '<span class="material-symbols-outlined">rocket_launch</span> Processar Link';
    } else {
        processBtn.innerHTML = '<span class="material-symbols-outlined">hourglass_empty</span> Processando...';
    }
}

function enableActionButtons(enabled) {
    // 🔥 RESPEITAR O forceDisabled
    const shouldEnable = enabled && !appState.forceDisabled;
    
    console.log(`🎯 ${shouldEnable ? 'HABILITANDO' : 'DESABILITANDO'} botões de ação`, {
        enabled,
        forceDisabled: appState.forceDisabled,
        phase: appState.processingPhase
    });
    
    if (viewJsonBtn) viewJsonBtn.disabled = !shouldEnable;
    if (generateFlyerBtn) generateFlyerBtn.disabled = !shouldEnable;
    if (exportBtn) exportBtn.disabled = !shouldEnable;
    
    debugStatus();
}

function isValidUrl(string) {
    try {
        new URL(string);
        return true;
    } catch (_) {
        return false;
    }
}

// Adicione esta função para debug
function debugStatus() {
    console.log('=== DEBUG STATUS ===');
    console.log('processingInProgress:', processingInProgress);
    console.log('currentData:', currentData);
    console.log('viewJsonBtn disabled:', viewJsonBtn?.disabled);
    console.log('generateFlyerBtn disabled:', generateFlyerBtn?.disabled);
    console.log('exportBtn disabled:', exportBtn?.disabled);
}

function closeAllModals() {
    sidebar.classList.remove('active');
    jsonModal.classList.remove('active');
    overlay.classList.remove('active');
}

function closeSettings() {
    sidebar.classList.remove('active');
    overlay.classList.remove('active');
}

async function saveApiKey() {
    if (!apiKeyInput) return;
    
    const apiKey = apiKeyInput.value.trim();
    
    if (!apiKey) {
        showNotification('Por favor, insira uma chave de API válida', 'error');
        return;
    }

    try {
        saveApiKeyBtn.disabled = true;
        saveApiKeyBtn.textContent = 'Salvando...';

        const response = await fetch(`${API_BASE_URL}/set-api-key`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ api_key: apiKey })
        });

        const data = await response.json();

        if (response.ok) {
            showNotification('Chave API salva com sucesso!', 'success');
            updateApiKeyStatus(true);
            apiKeyInput.value = '';
            apiKeyInput.type = 'password';
        } else {
            throw new Error(data.error || 'Erro ao salvar chave API');
        }

    } catch (error) {
        console.error('Erro ao salvar chave API:', error);
        showNotification(`Erro: ${error.message}`, 'error');
    } finally {
        saveApiKeyBtn.disabled = false;
        saveApiKeyBtn.textContent = 'Salvar Chave';
    }
}

async function loadCurrentApiKey() {
    try {
        const response = await fetch(`${API_BASE_URL}/get-api-key`);
        const data = await response.json();

        if (response.ok) {
            const hasApiKey = data.api_key_configured;
            updateApiKeyStatus(hasApiKey);
        } else {
            updateApiKeyStatus(false);
        }
    } catch (error) {
        console.error('Erro ao carregar status da API:', error);
        updateApiKeyStatus(false);
    }
}

function updateApiKeyStatus(isConfigured) {
    if (!apiKeyStatus) return;

    if (isConfigured) {
        apiKeyStatus.innerHTML = `
            <div class="api-key-status configured">
                <span class="material-symbols-outlined status-icon">check_circle</span>
                <span class="status-text">Chave API configurada</span>
            </div>
        `;
        if (apiKeyInput) {
            apiKeyInput.placeholder = 'Digite uma nova chave para substituir';
            apiKeyInput.value = '';
        }
    } else {
        apiKeyStatus.innerHTML = `
            <div class="api-key-status not-configured">
                <span class="material-symbols-outlined status-icon">warning</span>
                <span class="status-text">Chave API não configurada</span>
            </div>
        `;
        if (apiKeyInput) {
            apiKeyInput.placeholder = 'Insira sua chave de API';
        }
    }
}

function showNotification(message, type = 'info') {
    const existingNotification = document.querySelector('.notification');
    if (existingNotification) {
        existingNotification.remove();
    }

    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <span>${message}</span>
        <button onclick="this.parentElement.remove()">×</button>
    `;

    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === 'success' ? '#4CAF50' : type === 'error' ? '#f44336' : '#2196F3'};
        color: white;
        padding: 12px 20px;
        border-radius: 4px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        z-index: 10000;
        display: flex;
        align-items: center;
        gap: 10px;
        max-width: 400px;
        animation: slideIn 0.3s ease-out;
    `;

    notification.querySelector('button').style.cssText = `
        background: none;
        border: none;
        color: white;
        font-size: 18px;
        cursor: pointer;
        padding: 0;
        width: 20px;
        height: 20px;
        display: flex;
        align-items: center;
        justify-content: center;
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        if (notification.parentElement) {
            notification.remove();
        }
    }, 5000);
}

// Estilos dinâmicos
if (!document.querySelector('#dynamic-styles')) {
    const style = document.createElement('style');
    style.id = 'dynamic-styles';
    style.textContent = `
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        
        .result-card {
            background: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 8px;
            padding: 1.5rem;
        }
        
        .result-card h3 {
            color: #2c3e50;
            margin-bottom: 0.5rem;
        }
        
        .result-description {
            color: #666;
            line-height: 1.5;
            margin-bottom: 1rem;
        }
        
        .result-meta {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            color: #28a745;
            font-size: 0.9rem;
        }
    `;
    document.head.appendChild(style);
}