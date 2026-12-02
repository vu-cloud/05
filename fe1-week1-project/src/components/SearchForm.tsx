import React, { useState, useMemo } from 'react';
import { Search, User, Briefcase, Target, RotateCcw, CheckCircle2, AlertCircle } from 'lucide-react';
import { MOCK_CONTACTS, MOCK_CASES, PURPOSE_OPTIONS } from '../mock/mockData';
import { SearchFormPayload, PurposeType } from '../types/search';

interface SearchFormProps {
  onSearchSubmit: (payload: SearchFormPayload) => void;
  onReset: () => void;
}

export const SearchForm: React.FC<SearchFormProps> = ({ onSearchSubmit, onReset }) => {
  const [contactId, setContactId] = useState<string>('');
  const [caseId, setCaseId] = useState<string>('');
  const [purpose, setPurpose] = useState<PurposeType | ''>('');
  const [keyword, setKeyword] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  // Lọc danh sách Case tương ứng với Contact đang chọn
  const filteredCases = useMemo(() => {
    if (!contactId) return MOCK_CASES;
    return MOCK_CASES.filter((c) => c.contactId === contactId);
  }, [contactId]);

  const selectedContact = useMemo(
    () => MOCK_CONTACTS.find((c) => c.id === contactId),
    [contactId]
  );

  const selectedPurposeObj = useMemo(
    () => PURPOSE_OPTIONS.find((p) => p.value === purpose),
    [purpose]
  );

  const handleContactChange = (newContactId: string) => {
    setContactId(newContactId);
    setCaseId(''); // Reset case khi đổi contact để tránh lệch dữ liệu
    setError(null);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!contactId || !caseId || !purpose) {
      setError('Vui lòng chọn đầy đủ Contact, Case và Mục đích trước khi truy xuất dữ liệu.');
      return;
    }
    setError(null);
    onSearchSubmit({
      contactId,
      caseId,
      purpose,
      keyword: keyword.trim(),
    });
  };

  const handleClear = () => {
    setContactId('');
    setCaseId('');
    setPurpose('');
    setKeyword('');
    setError(null);
    onReset();
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
      {/* Header */}
      <div className="px-6 py-4 bg-slate-900 text-white flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Search className="w-5 h-5 text-blue-400" />
            Truy xuất Ngữ cảnh & Tạo Bản Nháp AI
          </h2>
          <p className="text-xs text-slate-300 mt-0.5">
            Chọn Contact, Case liên quan và Mục đích giao tiếp để chuẩn bị dữ liệu nguồn
          </p>
        </div>
        <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-blue-500/20 text-blue-300 border border-blue-400/30">
          UI Tĩnh
        </span>
      </div>

      {/* Form Body */}
      <form onSubmit={handleSubmit} className="p-6 space-y-6">
        {error && (
          <div className="p-3.5 rounded-lg bg-red-50 border border-red-200 flex items-start gap-2.5 text-sm text-red-700">
            <AlertCircle className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* 1. Chọn Contact */}
          <div className="space-y-2">
            <label htmlFor="contact-select" className="block text-sm font-medium text-slate-700">
              1. Khách hàng / Contact <span className="text-red-500">*</span>
            </label>
            <div className="relative">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <User className="h-4 w-4 text-slate-400" />
              </div>
              <select
                id="contact-select"
                value={contactId}
                onChange={(e) => handleContactChange(e.target.value)}
                className="block w-full pl-10 pr-4 py-2.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
              >
                <option value="">-- Chọn Contact khách hàng --</option>
                {MOCK_CONTACTS.map((contact) => (
                  <option key={contact.id} value={contact.id}>
                    {contact.fullName} - {contact.accountName}
                  </option>
                ))}
              </select>
            </div>
            {selectedContact && (
              <p className="text-xs text-slate-500 pl-1">
                Chức vụ: <span className="font-medium text-slate-700">{selectedContact.role}</span> • Email: {selectedContact.email}
              </p>
            )}
          </div>

          {/* 2. Chọn Case */}
          <div className="space-y-2">
            <label htmlFor="case-select" className="block text-sm font-medium text-slate-700">
              2. Hồ sơ vụ việc / Case <span className="text-red-500">*</span>
            </label>
            <div className="relative">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Briefcase className="h-4 w-4 text-slate-400" />
              </div>
              <select
                id="case-select"
                value={caseId}
                onChange={(e) => {
                  setCaseId(e.target.value);
                  setError(null);
                }}
                disabled={!contactId && filteredCases.length === 0}
                className="block w-full pl-10 pr-4 py-2.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:bg-slate-100 disabled:text-slate-400 transition-colors"
              >
                <option value="">
                  {contactId
                    ? `-- Chọn Case (${filteredCases.length} hồ sơ khả dụng) --`
                    : '-- Chọn Contact trước hoặc chọn Case --'}
                </option>
                {filteredCases.map((c) => (
                  <option key={c.id} value={c.id}>
                    [{c.caseCode}] {c.title} ({c.status})
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* 3. Chọn Mục đích (3 họ template tiếng Việt) */}
        <div className="space-y-2.5">
          <label className="block text-sm font-medium text-slate-700 flex items-center gap-1.5">
            <Target className="w-4 h-4 text-slate-500" />
            3. Mục đích giao tiếp (Template) <span className="text-red-500">*</span>
          </label>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
            {PURPOSE_OPTIONS.map((item) => {
              const isSelected = purpose === item.value;
              return (
                <button
                  key={item.value}
                  type="button"
                  onClick={() => {
                    setPurpose(item.value);
                    setError(null);
                  }}
                  className={`text-left p-4 rounded-xl border transition-all ${
                    isSelected
                      ? 'border-blue-600 bg-blue-50/70 ring-2 ring-blue-600/20'
                      : 'border-slate-200 hover:border-slate-300 hover:bg-slate-50'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className={`text-sm font-semibold ${isSelected ? 'text-blue-800' : 'text-slate-800'}`}>
                      {item.label.split(' (')[0]}
                    </span>
                    {isSelected && <CheckCircle2 className="w-4 h-4 text-blue-600 shrink-0" />}
                  </div>
                  <p className="text-xs text-slate-500 line-clamp-2">{item.description}</p>
                </button>
              );
            })}
          </div>
          {selectedPurposeObj && (
            <p className="text-xs text-blue-700 bg-blue-50 px-3 py-1.5 rounded-md inline-block">
              Đã chọn mẫu: <strong>{selectedPurposeObj.label}</strong>
            </p>
          )}
        </div>

        {/* 4. Từ khóa bổ sung (Optional) */}
        <div className="space-y-1.5">
          <label htmlFor="keyword-input" className="block text-sm font-medium text-slate-700">
            4. Ghi chú / Từ khóa lọc sự kiện (Tùy chọn)
          </label>
          <input
            id="keyword-input"
            type="text"
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            placeholder="Ví dụ: cuộc họp ngày 15/11, điều khoản thanh toán đợt 2..."
            className="block w-full px-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          />
        </div>

        {/* Action Buttons */}
        <div className="pt-4 border-t border-slate-100 flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={handleClear}
            className="inline-flex items-center gap-2 px-4 py-2.5 text-sm font-medium text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-slate-200 transition-colors"
          >
            <RotateCcw className="w-4 h-4" />
            Làm mới
          </button>
          <button
            type="submit"
            className="inline-flex items-center gap-2 px-5 py-2.5 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-1 shadow-sm transition-colors"
          >
            <Search className="w-4 h-4" />
            Tìm kiếm & Lấy dữ liệu
          </button>
        </div>
      </form>
    </div>
  );
};
