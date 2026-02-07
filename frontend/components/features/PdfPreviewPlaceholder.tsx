'use client';

interface PdfPreviewPlaceholderProps {
  pdfPath?: string;
  arxivId?: string;
  isLoading?: boolean;
}

export function PdfPreviewPlaceholder({ pdfPath, arxivId, isLoading }: PdfPreviewPlaceholderProps) {
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full bg-gray-100 rounded-lg">
        <div className="text-center">
          <div className="w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-gray-600">编译 PDF 中...</p>
        </div>
      </div>
    );
  }

  if (!pdfPath) {
    return (
      <div className="flex items-center justify-center h-full bg-gray-100 rounded-lg">
        <div className="text-center text-gray-500">
          <svg className="w-16 h-16 mx-auto mb-4 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <p>输入 arXiv 地址开始翻译</p>
          <p className="text-sm mt-2">翻译完成后将在此显示 PDF</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-center justify-center h-full bg-gray-100 rounded-lg">
      <div className="text-center">
        <svg className="w-16 h-16 mx-auto mb-4 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <p className="text-gray-700 font-medium">翻译完成</p>
        <p className="text-sm text-gray-500 mt-2">
          {arxivId ? `论文 ${arxivId}` : 'PDF 预览即将可用'}
        </p>
        <p className="text-xs text-gray-400 mt-4 break-all px-4">
          {pdfPath}
        </p>
      </div>
    </div>
  );
}
