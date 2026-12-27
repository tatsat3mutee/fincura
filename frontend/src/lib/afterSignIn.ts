const KEY = 'fincura_invite'

/** Someone opened a household invite while signed out. Keep the code until they have an account. */
export function keepInvite(pathname: string, search: string) {
  const code = pathname === '/household' && new URLSearchParams(search).get('code')
  if (code) sessionStorage.setItem(KEY, code)
}

export const forgetInvite = () => sessionStorage.removeItem(KEY)

/** Where to go once signed in: back to the invite, or the calendar. */
export function afterSignIn(): string {
  const code = sessionStorage.getItem(KEY)
  return code ? `/household?code=${encodeURIComponent(code)}` : '/dashboard'
}
