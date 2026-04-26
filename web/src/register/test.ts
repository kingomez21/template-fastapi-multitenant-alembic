const Test = {
    ABOUT: 'about',
    PERFIL: 'perfil',
} as const

const loadPages = async (page: string): Promise<void> => {
    switch (page) {
        case Test.ABOUT:
            const about = await import('../pages/test/about')
            return about.default()
        case Test.PERFIL:
            const perfil = await import('../pages/test/perfil')
            return perfil.default()
        default:
            console.log(`Not found: ${page}`)
            return Promise.resolve()
    }
}

export default loadPages