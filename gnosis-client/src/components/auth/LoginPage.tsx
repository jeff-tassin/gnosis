import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useLogin } from '@/hooks/useLogin'
import * as React from 'react'
import { useState } from 'react'

// Shown by the root layout whenever no one is logged in.
export function LoginPage() {
  const mutation = useLogin()

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    mutation.mutate({ username, password })
  }

  return (
    <div className="flex h-full items-center justify-center p-4">
      <div className="w-full max-w-sm">
        <h1 className="mb-1 flex items-center gap-2 text-2xl font-bold">
          <img src="/static/favicon.svg" alt="" className="size-8" />
          Gnosis
        </h1>
        <p className="mb-6 text-sm text-muted-foreground">
          Log in to your notes.
        </p>
        <form onSubmit={handleSubmit} className="grid gap-4">
          <div className="grid gap-2">
            <Label htmlFor="login-username">Username</Label>
            <Input
              id="login-username"
              autoComplete="username"
              autoFocus
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="login-password">Password</Label>
            <Input
              id="login-password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          {mutation.isError && (
            <p className="text-sm text-destructive-foreground">
              {mutation.error instanceof Error
                ? mutation.error.message
                : 'Failed to log in'}
            </p>
          )}
          <Button type="submit" disabled={mutation.isPending}>
            {mutation.isPending ? 'Logging in...' : 'Log In'}
          </Button>
        </form>
      </div>
    </div>
  )
}
