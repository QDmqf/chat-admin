import { createApp } from 'vue'
import Antd from 'ant-design-vue'
import dayjs from 'dayjs'
import 'dayjs/locale/zh-cn'
import 'ant-design-vue/dist/reset.css'
import '@/styles/index.less'
import App from './App.vue'
import router from './router'
import { pinia } from './stores'
import { setupMock } from './mock'
import { permissionDirective } from './directives/permission'

dayjs.locale('zh-cn')
setupMock()

const app = createApp(App)

app.use(pinia)
app.use(router)
app.use(Antd)
app.directive('permission', permissionDirective)

router.isReady().then(() => {
  app.mount('#app')
})
