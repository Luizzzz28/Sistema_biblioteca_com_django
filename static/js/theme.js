// Sistema de tema claro/escuro
// a escolha fica guardada no navegador (localStorage)
(function() {
    const root = document.documentElement;
    const toggleBtn = document.getElementById('theme-toggle');
    
    // Função para aplicar tema
    function apply(theme) {
        if (theme === 'dark') {
            root.classList.add('theme-dark');
        } else {
            root.classList.remove('theme-dark');
        }
        if (toggleBtn) {
            toggleBtn.textContent = theme === 'dark' ? '🌙' : '☀️';
        }
        localStorage.setItem('theme', theme);
    }
    
    // Carrega tema salvo ou detecta preferência do sistema
    const saved = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    apply(saved || (prefersDark ? 'dark' : 'light'));
    
    // Toggle ao clicar
    if (toggleBtn) {
        toggleBtn.addEventListener('click', function() {
            const current = root.classList.contains('theme-dark') ? 'dark' : 'light';
            apply(current === 'dark' ? 'light' : 'dark');
        });
    }
})();