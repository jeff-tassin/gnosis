// Full-width top bar of the logged-in layout. The brand sits on the left and
// the global controls (project picker, Find Note, New Note, TODO, user menu)
// are grouped on the right, inside the <nav>.
export function NavBar() {
  return (
    <header className="flex h-16 shrink-0 items-center gap-6 border-b bg-background px-6">
      <div className="flex min-w-0 flex-1 items-center" />
      <nav aria-label="Main" className="flex items-center gap-7" />
    </header>
  )
}
