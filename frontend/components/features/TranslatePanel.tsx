'use client';

import { useState, useCallback, useEffect } from 'react';
import { translateApi, CheckTranslationResponse } from '@/lib/api';
import type { ConnectionStatus, ModelConfig, StartTranslationRequest } from '@/types';

interface TranslatePanelProps {
  onTranslationStart: (taskId: string, arxivId: string) => void;
  onExistingFound: (data: CheckTranslationResponse) => void;
  connectionStatus: ConnectionStatus;
  isTranslating: boolean;
}

const CONNECTION_STATUS_LABELS: Record<ConnectionStatus, { text: string; color: string }> = {
  disconnected: { text: '未连接', color: 'bg-gray-400' },
  connecting: { text: '连接中...', color: 'bg-yellow-400' },
  connected: { text: '已连接', color: 'bg-green-500' },
  reconnecting: { text: '重连中...', color: 'bg-yellow-400' },
};

export function TranslatePanel({
  onTranslationStart,
  onExistingFound,
  connectionStatus,
  isTranslating,
}: TranslatePanelProps) {
  const [arxivUrl, setArxivUrl] = useState('');
  const [checking, setChecking] = useState(false);
  const [existingTranslation, setExistingTranslation] = useState<CheckTranslationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showModelConfig, setShowModelConfig] = useState(false);
  const [modelConfig, setModelConfig] = useState<ModelConfig>({
    sdk: null,
    model: '',
    highQuality: false,
  });

  const checkExisting = useCallback(async (url: string) => {
    if (!url.trim()) {
      setExistingTranslation(null);
      return;
    }

    setChecking(true);
    setError(null);

    try {
      const result = await translateApi.checkTranslation(url);
      setExistingTranslation(result);
      if (result.exists) {
        onExistingFound(result);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : '检查失败');
      setExistingTranslation(null);
    } finally {
      setChecking(false);
    }
  }, [onExistingFound]);

  useEffect(() => {
    const timer = setTimeout(() => {
      checkExisting(arxivUrl);
    }, 500);
    return () => clearTimeout(timer);
  }, [arxivUrl, checkExisting]);

  const handleTranslate = async () => {
    if (!arxivUrl.trim() || isTranslating) return;

    setError(null);

    try {
      const request: StartTranslationRequest = {
        arxiv_url: arxivUrl,
        high_quality: modelConfig.highQuality,
      };

      if (modelConfig.model) {
        request.model = modelConfig.model;
      }
      if (modelConfig.sdk) {
        request.sdk = modelConfig.sdk;
      }

      const result = await translateApi.startTranslation(request);
      onTranslationStart(result.task_id, result.arxiv_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : '启动翻译失败');
    }
  };

  const statusInfo = CONNECTION_STATUS_LABELS[connectionStatus];
  const buttonText = existingTranslation?.exists ? '重新翻译' : '翻译';

  return (
    <div className="flex flex-col h-full p-6 space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          arXiv 论文地址
        </label>
        <input
          type="text"
          name="arxiv_url"
          value={arxivUrl}
          onChange={(e) => setArxivUrl(e.target.value)}
          placeholder="https://arxiv.org/abs/2301.07041 或 2301.07041"
          className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
          disabled={isTranslating}
        />
        {checking && (
          <p className="mt-2 text-sm text-gray-500">正在检查...</p>
        )}
        {existingTranslation?.exists && (
          <div className="mt-2 p-3 bg-blue-50 border border-blue-200 rounded-lg">
            <p className="text-sm text-blue-800 font-medium">已翻译</p>
            {existingTranslation.metadata?.title && (
              <p className="text-sm text-blue-600 mt-1 truncate">
                {existingTranslation.metadata.title}
              </p>
            )}
          </div>
        )}
        {error && (
          <p className="mt-2 text-sm text-red-500">{error}</p>
        )}
      </div>

      <div className="border-t border-gray-200 pt-4">
        <button
          type="button"
          onClick={() => setShowModelConfig(!showModelConfig)}
          className="flex items-center text-sm text-gray-600 hover:text-gray-900"
        >
          <span className="mr-2">{showModelConfig ? '▼' : '▶'}</span>
          模型配置
        </button>

        {showModelConfig && (
          <div className="mt-4 space-y-4 p-4 bg-gray-50 rounded-lg">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                SDK
              </label>
              <select
                value={modelConfig.sdk || ''}
                onChange={(e) => setModelConfig(prev => ({
                  ...prev,
                  sdk: e.target.value === '' ? null : e.target.value as 'openai' | 'anthropic'
                }))}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                disabled={isTranslating}
              >
                <option value="">默认 (HTTP直连)</option>
                <option value="openai">OpenAI SDK</option>
                <option value="anthropic">Anthropic SDK</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                模型名称
              </label>
              <input
                type="text"
                value={modelConfig.model}
                onChange={(e) => setModelConfig(prev => ({ ...prev, model: e.target.value }))}
                placeholder="使用配置文件中的默认模型"
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                disabled={isTranslating}
              />
            </div>

            <div className="flex items-center">
              <input
                type="checkbox"
                id="highQuality"
                checked={modelConfig.highQuality}
                onChange={(e) => setModelConfig(prev => ({ ...prev, highQuality: e.target.checked }))}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                disabled={isTranslating}
              />
              <label htmlFor="highQuality" className="ml-2 text-sm text-gray-700">
                高质量模式 (更慢但更准确)
              </label>
            </div>
          </div>
        )}
      </div>

      <div className="flex-1" />

      <div className="space-y-3">
        <button
          onClick={handleTranslate}
          disabled={!arxivUrl.trim() || isTranslating || checking}
          className="w-full py-3 px-6 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
        >
          {isTranslating ? '翻译中...' : buttonText}
        </button>

        <div className="flex items-center justify-center gap-2 text-sm text-gray-500">
          <span className={`w-2 h-2 rounded-full ${statusInfo.color}`} />
          <span>{statusInfo.text}</span>
        </div>
      </div>
    </div>
  );
}
