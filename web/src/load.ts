import loadPages from './register/test'
import {MODULES} from './constant'

type ModulePage = {
    module: string
    page: string
}

const loadModule = (): ModulePage => {
    const path = window.location.pathname
    const module = path.split('/')[1] || 'home'
    const page = path.split('/')[2] || 'index'
    return { module, page }
}

const load = async (): Promise<void> => {
    const { module, page } = loadModule()
    
    switch (module) {
        case MODULES.TEST:
            await loadPages(page)
            break
        default:
            console.log(`Not found: ${module}`)
    }
}

export default load