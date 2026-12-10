import { ChevronDown, LogOut, User, UserRound } from 'lucide-react'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useLogout, type MeResponse } from '@/hooks/useLogin'

interface UserMenuProps {
  me: MeResponse
}

// The account block at the right of the nav bar: the user's name, then a
// chevron. The whole block opens the menu (D3). Below md the name and the
// divider are hidden, leaving the icon and the chevron.
export function UserMenu({ me }: UserMenuProps) {
  const logout = useLogout()
  const name = me.first_name ?? me.username

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={`Account menu for ${name}`}
        className="flex h-10 shrink-0 items-center gap-1.5 rounded-md px-1 md:px-2.5 text-sm text-muted-foreground outline-none hover:text-foreground focus-visible:ring-[3px] focus-visible:ring-ring/50 data-[state=open]:text-foreground"
      >
        <User className="size-4" />
        <span className="hidden max-w-32 truncate md:inline">{name}</span>
        <span aria-hidden className="mx-1 hidden h-6 w-px bg-border md:inline" />
        <ChevronDown className="size-4" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-40">
        {/* Placeholder until a profile page exists (D3). */}
        <DropdownMenuItem disabled>
          <UserRound />
          Profile
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem
          disabled={logout.isPending}
          onSelect={() => logout.mutate()}
        >
          <LogOut />
          Log out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
