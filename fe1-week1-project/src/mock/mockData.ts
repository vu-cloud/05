import { ContactItem, CaseItem } from '../types/search';

export const MOCK_CONTACTS: ContactItem[] = [
  {
    id: 'CNT-001',
    fullName: 'Nguyễn Văn An',
    accountName: 'Công ty Cổ phần Công nghệ ABC',
    role: 'Giám đốc Mua hàng',
    email: 'an.nguyen@abc-tech.vn',
  },
  {
    id: 'CNT-002',
    fullName: 'Trần Thị Bình',
    accountName: 'Tập đoàn Bán lẻ Phương Nam',
    role: 'Trưởng phòng Vận hành',
    email: 'binh.tran@phuongnam.vn',
  },
  {
    id: 'CNT-003',
    fullName: 'Lê Hoàng Cường',
    accountName: 'Công ty TNHH Logistics Toàn Cầu',
    role: 'Phó Giám đốc Dự án',
    email: 'cuong.le@global-log.vn',
  },
];

export const MOCK_CASES: CaseItem[] = [
  {
    id: 'CASE-101',
    caseCode: 'CS-2026-001',
    title: 'Triển khai hệ thống ERP Giai đoạn 1',
    contactId: 'CNT-001',
    status: 'Active',
    lastUpdated: '2026-11-18T10:30:00Z',
  },
  {
    id: 'CASE-102',
    caseCode: 'CS-2026-002',
    title: 'Gia hạn hợp đồng bảo trì Server 2027',
    contactId: 'CNT-001',
    status: 'Pending',
    lastUpdated: '2026-11-19T08:15:00Z',
  },
  {
    id: 'CASE-201',
    caseCode: 'CS-2026-014',
    title: 'Nâng cấp hạ tầng POS 50 chi nhánh',
    contactId: 'CNT-002',
    status: 'Active',
    lastUpdated: '2026-11-17T16:45:00Z',
  },
  {
    id: 'CASE-301',
    caseCode: 'CS-2026-029',
    title: 'Báo giá giải pháp theo dõi vận đơn AI',
    contactId: 'CNT-003',
    status: 'Active',
    lastUpdated: '2026-11-19T14:20:00Z',
  },
];

export const PURPOSE_OPTIONS = [
  {
    value: 'meeting_recap',
    label: 'Meeting Recap (Tổng kết cuộc họp)',
    description: 'Tóm tắt nội dung trao đổi, các đầu việc đã thống nhất và bước tiếp theo.',
  },
  {
    value: 'quote_followup',
    label: 'Quote Follow-up (Theo dõi báo giá)',
    description: 'Nhắc nhở và làm rõ các hạng mục chi phí, điều khoản trong báo giá đã gửi.',
  },
  {
    value: 'service_progress',
    label: 'Service Progress (Cập nhật tiến độ dịch vụ)',
    description: 'Báo cáo tình trạng triển khai hiện tại và các mốc hoàn thành tiếp theo.',
  },
] as const;
