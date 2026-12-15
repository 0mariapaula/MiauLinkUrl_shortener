document.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-copy-url]');
    if (!button) return;
    const status = document.getElementById('copy-status');
    try {
        await navigator.clipboard.writeText(button.dataset.copyUrl);
        status.textContent = 'Link copiado!';
    } catch {
        status.textContent = 'Não foi possível copiar. Selecione o endereço do link e copie manualmente.';
    }
});
