import type { Router } from 'vue-router'
import NProgress from 'nprogress'
import 'nprogress/nprogress.css'
import { useUserStore } from '@/stores/user'
import { useTabsStore } from '@/stores/tabs'

NProgress.configure({ showSpinner: false, trickleSpeed: 120, minimum: 0.15 })

function setDocumentTitle(title?: string): void {
  const appTitle = import.meta.env.VITE_APP_TITLE || 'ChatAdmin'
  document.title = title ? `${title} · ${appTitle}` : appTitle
}

export function setupRouterGuard(router: Router): void {
  router.beforeEach(async (to) => {
    NProgress.start()
    setDocumentTitle(to.meta.title)

    const userStore = useUserStore()

    if (to.path === '/login') {
      if (userStore.isLoggedIn) return { path: '/business/orders', replace: true }
      return true
    }

    if (!userStore.token) {
      return {
        path: '/login',
        query: to.fullPath === '/' ? undefined : { redirect: to.fullPath },
        replace: true,
      }
    }

    if (!userStore.profile) {
      try {
        await userStore.fetchProfile()
      } catch {
        userStore.resetState()
        return {
          path: '/login',
          query: { redirect: to.fullPath },
          replace: true,
        }
      }
    }

    if (to.path !== '/403' && !userStore.hasPermission(to.meta.permission)) {
      return { path: '/403', replace: true }
    }

    return true
  })

  router.afterEach((to) => {
    NProgress.done()
    if (to.path !== '/login' && to.meta.title && !to.meta.hideTab) {
      useTabsStore().addTab(to)
    }
  })

  router.onError(() => {
    NProgress.done()
  })
}
