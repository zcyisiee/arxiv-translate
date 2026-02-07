import Link from 'next/link';
import { usePathname } from 'next/navigation';

export function Sidebar() {
  return (
    <aside className="w-64 h-screen bg-sidebar-bg border-r border-sidebar-border flex flex-col fixed left-0 top-0">
      <div className="p-6 border-b border-sidebar-border">
        <h1 className="text-2xl font-bold text-primary">ieeA</h1>
      </div>
      
      <nav className="flex-1 p-4 space-y-2">
        <NavItem href="/" icon="📄" label="翻译" />
        <NavItem href="/history" icon="📚" label="历史" />
        <NavItem href="/settings" icon="⚙️" label="设置" />
      </nav>
      
      <div className="p-4 border-t border-sidebar-border text-xs text-gray-500 text-center">
        v0.1.0
      </div>
    </aside>
  );
}

function NavItem({ href, icon, label }: { href: string; icon: string; label: string }) {
  // We'll implement client-side active state logic if needed, 
  // but for a server component (or default), we might need "use client" for usePathname.
  // Let's make the NavItem a client component or just simple link for now.
  // Ideally Sidebar should be a client component to highlight active route.
  return (
    <Link 
      href={href}
      className="flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-white hover:shadow-sm transition-all text-gray-700 hover:text-primary"
    >
      <span>{icon}</span>
      <span className="font-medium">{label}</span>
    </Link>
  );
}
