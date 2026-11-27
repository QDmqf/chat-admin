<script setup lang="ts">
import { computed, type Component } from 'vue'
import {
  AppstoreOutlined,
  FileTextOutlined,
  HistoryOutlined,
  LoginOutlined,
  MenuOutlined,
  MessageOutlined,
  MonitorOutlined,
  RobotOutlined,
  SafetyCertificateOutlined,
  SettingOutlined,
  ShoppingOutlined,
  TeamOutlined,
} from '@ant-design/icons-vue'

const props = defineProps<{
  name?: string
}>()

const icons: Record<string, Component> = {
  setting: SettingOutlined,
  team: TeamOutlined,
  safety: SafetyCertificateOutlined,
  menu: MenuOutlined,
  shopping: ShoppingOutlined,
  'file-text': FileTextOutlined,
  message: MessageOutlined,
  monitor: MonitorOutlined,
  login: LoginOutlined,
  history: HistoryOutlined,
  robot: RobotOutlined,
}

const icon = computed(() => icons[props.name || ''] || AppstoreOutlined)
</script>

<template>
  <component :is="icon" />
</template>
