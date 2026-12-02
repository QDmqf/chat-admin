import type { RouteRecordRaw } from 'vue-router';

export const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login/index.vue'),
    meta: {
      title: '登录',
      hidden: true,
    },
  },
  {
    path: '/',
    component: () => import('@/layouts/BasicLayout.vue'),
    redirect: '/business/orders',
    children: [
      {
        path: 'agent',
        name: 'AgentAssistant',
        component: () => import('@/views/agent/index.vue'),
        meta: {
          title: '智能助手',
          icon: 'robot',
          keepAlive: true,
          permission: 'agent:use',
        },
      },
      {
        path: 'agent-learn',
        name: 'AgentAssistantLearn',
        component: () => import('@/views/agent_learn/index.vue'),
        meta: {
          title: '智能助手-练习',
          icon: 'robot',
          keepAlive: true,
          permission: 'agent:use',
        },
      },
      {
        path: 'system',
        name: 'SystemGroup',
        component: () => import('@/layouts/RouteView.vue'),
        redirect: '/system/users',
        meta: {
          title: '系统管理',
          icon: 'setting',
        },
        children: [
          {
            path: 'users',
            name: 'SystemUsers',
            component: () => import('@/views/system/users/index.vue'),
            meta: {
              title: '用户管理',
              icon: 'team',
              keepAlive: true,
              permission: 'system:user:list',
            },
          },
          {
            path: 'roles',
            name: 'SystemRoles',
            component: () => import('@/views/system/roles/index.vue'),
            meta: {
              title: '角色管理',
              icon: 'safety',
              keepAlive: true,
              permission: 'system:role:list',
            },
          },
          {
            path: 'menus',
            name: 'SystemMenus',
            component: () => import('@/views/system/menus/index.vue'),
            meta: {
              title: '菜单管理',
              icon: 'menu',
              keepAlive: true,
              permission: 'system:menu:list',
            },
          },
        ],
      },
      {
        path: 'business',
        name: 'BusinessGroup',
        component: () => import('@/layouts/RouteView.vue'),
        redirect: '/business/orders',
        meta: {
          title: '业务管理',
          icon: 'shopping',
        },
        children: [
          {
            path: 'orders',
            name: 'BusinessOrders',
            component: () => import('@/views/business/orders/index.vue'),
            meta: {
              title: '订单管理',
              icon: 'file-text',
              affix: true,
              keepAlive: true,
              permission: 'business:order:list',
            },
          },
        ],
      },
      {
        path: 'monitor',
        name: 'MonitorGroup',
        component: () => import('@/layouts/RouteView.vue'),
        redirect: '/monitor/login-logs',
        meta: {
          title: '系统监控',
          icon: 'monitor',
        },
        children: [
          {
            path: 'login-logs',
            name: 'MonitorLoginLogs',
            component: () => import('@/views/monitor/login-logs/index.vue'),
            meta: {
              title: '登录日志',
              icon: 'login',
              keepAlive: true,
              permission: 'monitor:log:list',
            },
          },
          {
            path: 'operation-logs',
            name: 'MonitorOperationLogs',
            component: () => import('@/views/monitor/operation-logs/index.vue'),
            meta: {
              title: '操作日志',
              icon: 'history',
              keepAlive: true,
              permission: 'monitor:log:list',
            },
          },
        ],
      },
      {
        path: 'profile',
        name: 'ProfileView',
        component: () => import('@/views/profile/index.vue'),
        meta: {
          title: '个人中心',
          hidden: true,
          keepAlive: true,
          permission: 'profile:view',
        },
      },
      {
        path: '403',
        name: 'Forbidden',
        component: () => import('@/views/error/403.vue'),
        meta: {
          title: '无权访问',
          hidden: true,
          hideTab: true,
        },
      },
      {
        path: '404',
        name: 'NotFound',
        component: () => import('@/views/error/404.vue'),
        meta: {
          title: '页面不存在',
          hidden: true,
          hideTab: true,
        },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/404',
    meta: { hidden: true },
  },
];
