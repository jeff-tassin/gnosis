import { createFileRoute } from '@tanstack/react-router'
import { AutoLogin } from '@/components/auth/AutoLogin'

export const Route = createFileRoute('/jeff')({
  component: AutoLogin,
})
