function initPerfil() {
    const testPerfil: HTMLElement | null = document.getElementById('text_perfil')
    
    if (testPerfil) {
        testPerfil.textContent = '¡Hola desde el módulo de perfil! Este texto fue cargado dinámicamente por JavaScript.'
    }
    
}

export default initPerfil