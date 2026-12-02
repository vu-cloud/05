export type PurposeType = 
  | 'meeting_recap' 
  | 'quote_followup' 
  | 'service_progress';

export interface ContactItem {
  id: string;
  fullName: string;
  accountName: string;
  role: string;
  email: string;
}

export interface CaseItem {
  id: string;
  caseCode: string;
  title: string;
  contactId: string;
  status: 'Active' | 'Pending' | 'Closed';
  lastUpdated: string;
}

export interface SearchFormPayload {
  contactId: string;
  caseId: string;
  purpose: PurposeType | '';
  keyword: string;
}
