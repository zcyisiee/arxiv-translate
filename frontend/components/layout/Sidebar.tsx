'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';

export function Sidebar() {
  const pathname = usePathname();
  
  return (
    <aside className="w-64 h-screen bg-gray-50 border-r border-gray-200 flex flex-col fixed left-0 top-0 z-10">
      <div className="p-6 border-b border-gray-200">
        <h1 className="text-2xl font-bold text-blue-600">ieeA</h1>
        <p className="text-xs text-gray-500 mt-1">arXiv 论文翻译</p>
      </div>
      
      <nav className="flex-1 p-4 space-y-1">
        <NavItem href="/" icon="📄" label="翻译" active={pathname === '/'} />
        <NavItem href="/history" icon="📚" label="历史" active={pathname === '/history'} />
        <NavItem href="/settings" icon="⚙️" label="设置" active={pathname === '/settings'} />
      </nav>
      
      <div className="p-4 border-t border-gray-200 text-xs text-gray-400 text-center">
        v0.1.0
      </div>
    </aside>
  );
}

function NavItem({ href, icon, label, active }: { href: string; icon: string; label: string; active: boolean }) {
  return (
    <Link 
      href={href}
      className={`flex items-center gap-3 px-4 py-3 rounded-lg transition-all ${
        active 
          ? 'bg-blue-50 text-blue-600 font-medium' 
          : 'text-gray-600 hover:bg-white hover:shadow-sm hover:text-blue-600'
      }`}
    >
      <span>{icon}</span>
      <span>{label}</span>
    </Link>
  );
}
