const PATHS: Record<string, string> = {
  calendar: 'M4 6h16v14H4zM4 10h16M8 3v5M16 3v5',
  entries: 'M5 4h14v17l-3-2-2 2-2-2-2 2-2-2-3 2zM9 9h6M9 13h6',
  bills: 'M12 3v3M6 10a6 6 0 0 1 12 0v5l2 3H4l2-3zM10 21h4',
  budgets: 'M4 20V13M10 20V8M16 20V11M21 20H3M22 5H2',
  goals: 'M5 21V4M5 5h13l-3 4 3 4H5',
  splits: 'M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6M16 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6M2 20c0-3 2.5-5 6-5s6 2 6 5M16 15c3.500 0 6 2 6 5',
  reports: 'M4 20V4M4 20h17M8 16l4-5 3 3 5-7',
  plan: 'M4 7h16v13H4zM4 7l2-3h12l2 3M12 11v5M9.500 13.500h5',
  import: 'M12 3v12M7 10l5 5 5-5M4 20h16',
  home: 'M3 11l9-8 9 8M6 9v11h12V9M10 20v-6h4v6',
  calculators: 'M5 3h14v18H5zM8 7h8M8 12h1M12 12h1M16 12h0M8 16h1M12 16h1M16 16h0',
  invite: 'M4 5h16v14H4zM4 6l8 7 8-7',
  settings: 'M4 7h10M18 7h2M4 17h2M10 17h10M16 4.500v5M8 14.500v5',
  more: 'M4 7h16M4 12h16M4 17h16',
  plus: 'M12 5v14M5 12h14',
  signout: 'M14 4h5v16h-5M10 8l-4 4 4 4M6 12h10',
}

export default function Icon({ name }: { name: string }) {
  return <svg className="icon" viewBox="0 0 24 24" aria-hidden="true"><path d={PATHS[name]} /></svg>
}
