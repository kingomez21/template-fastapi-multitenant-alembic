import './style.css'
  
function init() {
    console.log('App initialized')
    import('./load').then(({ default: load }) => {
        load().catch(err => console.error('Error loading page:', err))
    })
}

init()