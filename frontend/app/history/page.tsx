export default function HistoryPage() {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-3xl font-bold">历史记录</h1>
        <p className="text-gray-500 mt-2">查看过往的翻译任务</p>
      </header>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
        <div className="p-8 text-center text-gray-500">
          <p>暂无翻译记录</p>
        </div>
      </div>
    </div>
  );
}
