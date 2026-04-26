function initAbout() {
    const aboutText: HTMLElement | null = document.getElementById('text_about')
    
    if (aboutText) {
        aboutText.textContent = '¡Hola desde el módulo de about! Este texto fue cargado dinámicamente por JavaScript.'
    }
    
}

export default initAbout