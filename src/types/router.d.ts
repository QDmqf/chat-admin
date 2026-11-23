import 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    icon?: string
    hidden?: boolean
    hideTab?: boolean
    affix?: boolean
    keepAlive?: boolean
    permission?: string
    activeMenu?: string
  }
}
