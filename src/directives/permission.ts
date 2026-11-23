import type { Directive } from 'vue'
import { useUserStore } from '@/stores/user'

export const permissionDirective: Directive<HTMLElement, string> = {
  mounted(el, binding) {
    const userStore = useUserStore()
    if (binding.value && !userStore.hasPermission(binding.value)) {
      el.parentNode?.removeChild(el)
    }
  },
}
