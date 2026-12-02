import { useState } from 'react';
import { SearchForm } from './components/SearchForm';
import { SearchFormPayload } from './types/search';
import { MOCK_CONTACTS, MOCK_CASES, PURPOSE_OPTIONS } from './mock/mockData';
import { FileText, Database } from 'lucide-react';

function App() {
  const [submittedData, setSubmittedData] = useState<SearchFormPayload | null>(null);

  const selectedContact = MOCK_CONTACTS.find((c) => c.id === submittedData?.contactId);
  const selectedCase = MOCK_CASES.find((c) => c.id === submittedData?.caseId);
  const selectedPurpose = PURPOSE_OPTIONS.find((p) => p.value === submittedData?.purpose);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Top Navbar */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white font-bold text-sm">
              AI
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-900 leading-tight">
                Workspace Soạn Thảo Thông Minh
              </h1>
              <p className="text-xs text-slate-500">Phân hệ FE1 • Khởi tạo & Tìm kiếm</p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-500 bg-slate-100 px-3 py-1.5 rounded-md">
            <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
            <span>Môi trường: Local / Dev</span>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        <SearchForm
          onSearchSubmit={(payload) => setSubmittedData(payload)}
          onReset={() => setSubmittedData(null)}
        />

        {/* Khu vực hiển thị kết quả Mockup (Sẽ nối API BE1 ở Tuần 2) */}
        {submittedData && (
          <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 space-y-4 animate-fade-in">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h3 className="text-sm font-semibold text-slate-800 flex items-center gap-2">
                <Database className="w-4 h-4 text-blue-600" />
                Payload chuẩn bị gửi sang API BE1 (Preview)
              </h3>
              <span className="text-xs text-slate-400">Ready for Week 2 Integration</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
              <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/80">
                <span className="text-xs text-slate-500 block mb-1">Contact đã chọn</span>
                <p className="font-semibold text-slate-900">{selectedContact?.fullName}</p>
                <p className="text-xs text-slate-600">{selectedContact?.accountName}</p>
              </div>
              <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/80">
                <span className="text-xs text-slate-500 block mb-1">Case đã chọn</span>
                <p className="font-semibold text-slate-900">{selectedCase?.caseCode}</p>
                <p className="text-xs text-slate-600">{selectedCase?.title}</p>
              </div>
              <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200/80">
                <span className="text-xs text-slate-500 block mb-1">Mục đích (Template)</span>
                <p className="font-semibold text-blue-700">{selectedPurpose?.label}</p>
                {submittedData.keyword && (
                  <p className="text-xs text-slate-600 mt-1">Từ khóa: "{submittedData.keyword}"</p>
                )}
              </div>
            </div>

            <div className="bg-slate-900 text-slate-200 p-4 rounded-lg text-xs font-mono overflow-x-auto">
              <div className="flex items-center gap-1.5 text-slate-400 mb-2">
                <FileText className="w-3.5 h-3.5" />
                <span>JSON Request Payload:</span>
              </div>
              <pre>{JSON.stringify(submittedData, null, 2)}</pre>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
