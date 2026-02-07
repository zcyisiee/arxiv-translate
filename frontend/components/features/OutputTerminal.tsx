'use client';

import { useRef, useEffect } from 'react';

interface OutputLine {
  id: number;
  text: string;
  timestamp: string;
  type: 'output' | 'progress' | 'error' | 'complete';
}

interface OutputTerminalProps {
  lines: OutputLine[];
  onDebugClick?: () => void;
  outputPath?: string;
}

export function OutputTerminal({ lines, onDebugClick, outputPath }: OutputTerminalProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight;
    }
  }, [lines]);

  const getLineColor = (type: OutputLine['type']) => {
    switch (type) {
      case 'error':
        return 'text-red-400';
      case 'progress':
        return 'text-blue-400';
      case 'complete':
        return 'text-green-400';
      default:
        return 'text-gray-100';
    }
  };

  return (
    <div className="flex flex-col h-full bg-gray-900 rounded-lg overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700">
        <span className="text-sm text-gray-300 font-medium">翻译输出</span>
        {outputPath && (
          <button
            onClick={onDebugClick}
            className="px-3 py-1 text-xs bg-gray-700 text-gray-300 rounded hover:bg-gray-600 transition-colors"
          >
            Debug (VSCode)
          </button>
        )}
      </div>
      
      <div
        ref={containerRef}
        className="flex-1 p-4 overflow-auto font-mono text-sm"
      >
        {lines.length === 0 ? (
          <p className="text-gray-500">等待翻译开始...</p>
        ) : (
          lines.map((line) => (
            <div key={line.id} className={`${getLineColor(line.type)} leading-relaxed`}>
              <span className="text-gray-600 select-none">[{line.timestamp.split('T')[1]?.slice(0, 8) || ''}] </span>
              {line.text}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
