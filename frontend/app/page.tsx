'use client';

import { useState, useCallback, useRef, useEffect } from 'react';
import { TranslatePanel } from '@/components/features/TranslatePanel';
import { OutputTerminal } from '@/components/features/OutputTerminal';
import { PdfPreviewPlaceholder } from '@/components/features/PdfPreviewPlaceholder';
import { TranslateWebSocket } from '@/lib/websocket';
import type { CheckTranslationResponse } from '@/lib/api';
import type { ConnectionStatus, WSMessage } from '@/types';

interface OutputLine {
  id: number;
  text: string;
  timestamp: string;
  type: 'output' | 'progress' | 'error' | 'complete';
}

export default function HomePage() {
  const [isTranslating, setIsTranslating] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>('disconnected');
  const [outputLines, setOutputLines] = useState<OutputLine[]>([]);
  const [pdfPath, setPdfPath] = useState<string | undefined>();
  const [currentArxivId, setCurrentArxivId] = useState<string | undefined>();
  const [outputPath, setOutputPath] = useState<string | undefined>();
  
  const lineIdRef = useRef(0);
  const wsRef = useRef<TranslateWebSocket | null>(null);

  const addLine = useCallback((text: string, type: OutputLine['type'] = 'output') => {
    setOutputLines(prev => [...prev, {
      id: lineIdRef.current++,
      text,
      timestamp: new Date().toISOString(),
      type,
    }]);
  }, []);

  const handleMessage = useCallback((msg: WSMessage) => {
    switch (msg.type) {
      case 'output':
        if (msg.data) {
          addLine(msg.data, 'output');
        }
        break;
      case 'progress':
        if (msg.data) {
          addLine(`[进度] ${msg.data}`, 'progress');
        }
        break;
      case 'error':
        if (msg.error) {
          addLine(`[错误] ${msg.error}`, 'error');
        }
        setIsTranslating(false);
        break;
      case 'complete':
        addLine('翻译完成!', 'complete');
        if (msg.output_path) {
          setPdfPath(msg.output_path);
          setOutputPath(msg.output_path);
        }
        setIsTranslating(false);
        break;
    }
  }, [addLine]);

  const handleStatusChange = useCallback((status: ConnectionStatus) => {
    setConnectionStatus(status);
  }, []);

  const handleTranslationStart = useCallback((taskId: string, arxivId: string) => {
    setIsTranslating(true);
    setOutputLines([]);
    setCurrentArxivId(arxivId);
    setPdfPath(undefined);
    setOutputPath(undefined);
    lineIdRef.current = 0;

    addLine(`开始翻译论文 ${arxivId}...`, 'progress');

    if (wsRef.current) {
      wsRef.current.close();
    }

    const ws = new TranslateWebSocket(taskId, handleMessage, handleStatusChange);
    wsRef.current = ws;
    ws.connect();
  }, [addLine, handleMessage, handleStatusChange]);

  const handleExistingFound = useCallback((data: CheckTranslationResponse) => {
    if (data.exists && data.pdf_path) {
      setPdfPath(data.pdf_path);
      setOutputPath(data.pdf_path.replace(/\/[^/]+$/, ''));
    }
    setCurrentArxivId(data.arxiv_id);
  }, []);

  const handleDebugClick = useCallback(() => {
    if (outputPath) {
      window.open(`vscode://file${outputPath}`, '_blank');
    }
  }, [outputPath]);

  useEffect(() => {
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  return (
    <div className="h-screen flex">
      <div className="w-96 border-r border-gray-200 bg-white flex flex-col">
        <TranslatePanel
          onTranslationStart={handleTranslationStart}
          onExistingFound={handleExistingFound}
          connectionStatus={connectionStatus}
          isTranslating={isTranslating}
        />
      </div>

      <div className="flex-1 flex flex-col">
        <div className="flex-1 p-4">
          <PdfPreviewPlaceholder
            pdfPath={pdfPath}
            arxivId={currentArxivId}
            isLoading={isTranslating}
          />
        </div>

        <div className="h-72 p-4 pt-0">
          <OutputTerminal
            lines={outputLines}
            onDebugClick={handleDebugClick}
            outputPath={outputPath}
          />
        </div>
      </div>
    </div>
  );
}
