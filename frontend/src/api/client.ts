import type {
  User,
  ReportDetail,
  ReportSummary,
  DashboardKPIs,
  RuleDistribution,
  PrecursorDensity,
  BarrierRanking,
  DatasetInfo,
  ModelVersionInfo
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://sentinelsif-prototype.onrender.com';

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem('sentinel_token');
  const customKey = localStorage.getItem('sentinel_gemini_key');
  const headers: Record<string, string> = {};
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  if (customKey && customKey.trim()) {
    const key = customKey.trim();
    headers['X-Gemini-API-Key'] = key;
    headers['X-Gemini-Key'] = key;
    headers['X-API-Key'] = key;
    headers['gemini-api-key'] = key;
  }
  return headers;
}

function extractErrorMessage(errJson: any, status: number, statusText: string): string {
  if (!errJson) return `HTTP ${status}: ${statusText}`;

  // Handle FastAPI 422 validation error array format: [{loc: [...], msg: "..."}]
  if (Array.isArray(errJson.detail)) {
    return errJson.detail
      .map((err: any) => {
        const field = Array.isArray(err.loc)
          ? err.loc.filter((l: any) => l !== 'body').join('.')
          : '';
        const msg = err.msg || err.message || JSON.stringify(err);
        return field ? `${field}: ${msg}` : msg;
      })
      .join(' | ');
  }

  // Handle string detail
  if (typeof errJson.detail === 'string') {
    return errJson.detail;
  }

  // Handle nested object detail
  if (typeof errJson.detail === 'object' && errJson.detail !== null) {
    return errJson.detail.msg || errJson.detail.message || JSON.stringify(errJson.detail);
  }

  // Handle message or error keys
  if (typeof errJson.message === 'string') {
    return errJson.message;
  }

  if (typeof errJson.error === 'string') {
    return errJson.error;
  }

  return `HTTP ${status}: ${statusText}`;
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (res.status === 401) {
    localStorage.removeItem('sentinel_token');
    localStorage.removeItem('sentinel_user');
    window.dispatchEvent(new Event('auth_expired'));
    throw new Error('Session expired. Please log in again.');
  }

  if (!res.ok) {
    let errorDetail = `HTTP ${res.status}: ${res.statusText}`;
    try {
      const errJson = await res.json();
      errorDetail = extractErrorMessage(errJson, res.status, res.statusText);
    } catch {
      errorDetail = `HTTP ${res.status}: ${res.statusText}`;
    }
    throw new Error(errorDetail);
  }

  return res.json();
}

export const api = {
  // Auth
  async login(email: string, password: string): Promise<{ access_token: string; user: User }> {
    const res = await fetch(`${API_BASE_URL}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.trim(), password })
    });
    return handleResponse(res);
  },

  async signup(email: string, password: string, full_name: string): Promise<{ access_token: string; user: User }> {
    const res = await fetch(`${API_BASE_URL}/api/auth/signup`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.trim(),
        password,
        full_name: full_name.trim(),
        fullName: full_name.trim(),
        name: full_name.trim()
      })
    });
    return handleResponse(res);
  },

  async getMe(): Promise<User> {
    const res = await fetch(`${API_BASE_URL}/api/auth/me`, {
      headers: getAuthHeaders()
    });
    return handleResponse(res);
  },

  // Reports
  async submitTextReport(payload: {
    raw_text: string;
    text?: string;
    incident_text?: string;
    description?: string;
    source_type?: string;
    country?: string;
    company_context?: string;
    sector?: string;
    api_key?: string;
    gemini_api_key?: string;
  }): Promise<ReportDetail> {
    const activeKey = (payload.api_key || localStorage.getItem('sentinel_gemini_key') || '').trim();
    console.log("Sending API Key (Text):", activeKey ? `${activeKey.slice(0, 6)}... (length: ${activeKey.length})` : "(empty)");

    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...getAuthHeaders()
    };
    if (activeKey) {
      headers['X-Gemini-API-Key'] = activeKey;
      headers['X-Gemini-Key'] = activeKey;
      headers['X-API-Key'] = activeKey;
      headers['gemini-api-key'] = activeKey;
    }

    const res = await fetch(`${API_BASE_URL}/api/reports`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        raw_text: payload.raw_text,
        text: payload.raw_text,
        incident_text: payload.raw_text,
        description: payload.raw_text,
        source_type: payload.source_type || 'manual_paste',
        country: payload.country || 'India',
        company_context: payload.company_context || 'Oil India Limited context',
        sector: payload.sector || 'Oil and Gas',
        api_key: activeKey || undefined,
        gemini_api_key: activeKey || undefined,
        apiKey: activeKey || undefined
      })
    });
    return handleResponse(res);
  },

  async submitPdfReport(formData: FormData, customApiKey?: string): Promise<ReportDetail> {
    const activeKey = (customApiKey || localStorage.getItem('sentinel_gemini_key') || '').trim();
    console.log("Sending API Key (PDF):", activeKey ? `${activeKey.slice(0, 6)}... (length: ${activeKey.length})` : "(empty)");

    const headers = getAuthHeaders();
    if (activeKey) {
      headers['X-Gemini-API-Key'] = activeKey;
      headers['X-Gemini-Key'] = activeKey;
      headers['X-API-Key'] = activeKey;
      headers['gemini-api-key'] = activeKey;
    }
    const res = await fetch(`${API_BASE_URL}/api/reports`, {
      method: 'POST',
      headers,
      body: formData
    });
    return handleResponse(res);
  },

  async listReports(filterBucket?: string, filterReview?: boolean, sourceType?: string): Promise<ReportSummary[]> {
    const params = new URLSearchParams();
    if (filterBucket) params.append('filter_bucket', filterBucket);
    if (filterReview !== undefined) params.append('filter_review', String(filterReview));
    if (sourceType) params.append('source_type', sourceType);

    const url = `${API_BASE_URL}/api/reports${params.toString() ? '?' + params.toString() : ''}`;
    const res = await fetch(url, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  async getReport(id: string): Promise<ReportDetail> {
    const res = await fetch(`${API_BASE_URL}/api/reports/${id}`, {
      headers: getAuthHeaders()
    });
    return handleResponse(res);
  },

  async submitFeedback(id: string, payload: {
    action: 'Confirm' | 'Override' | 'Edit';
    corrected_classification: string;
    corrected_rules?: string[];
    reason: string;
  }) {
    const res = await fetch(`${API_BASE_URL}/api/reports/${id}/feedback`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeaders()
      },
      body: JSON.stringify(payload)
    });
    return handleResponse(res);
  },

  // Dashboard
  async getKPIs(): Promise<DashboardKPIs> {
    const res = await fetch(`${API_BASE_URL}/api/dashboard`, {
      headers: getAuthHeaders()
    });
    return handleResponse(res);
  },

  async getRuleDistribution(): Promise<RuleDistribution[]> {
    const res = await fetch(`${API_BASE_URL}/api/dashboard/rules`, {
      headers: getAuthHeaders()
    });
    return handleResponse(res);
  },

  async getPrecursors(): Promise<{
    activity_density: PrecursorDensity[];
    location_density: PrecursorDensity[];
    barrier_rankings: BarrierRanking[];
    trend_over_time: Array<{ date: string; count: number }>;
  }> {
    const res = await fetch(`${API_BASE_URL}/api/dashboard/precursors`, {
      headers: getAuthHeaders()
    });
    return handleResponse(res);
  },

  // Datasets & Models
  async listDatasets(): Promise<DatasetInfo[]> {
    const res = await fetch(`${API_BASE_URL}/api/datasets`, {
      headers: getAuthHeaders()
    });
    return handleResponse(res);
  },

  async listModels(): Promise<ModelVersionInfo[]> {
    const res = await fetch(`${API_BASE_URL}/api/models`, {
      headers: getAuthHeaders()
    });
    return handleResponse(res);
  },

  async trainModel(payload: {
    model_target: string;
    selected_dataset_ids: string[];
    random_seed?: number;
  }): Promise<{ status: string; model_name: string; version: string; dataset_ids: string[]; metrics: any; message: string }> {
    const res = await fetch(`${API_BASE_URL}/api/models/train`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeaders()
      },
      body: JSON.stringify(payload)
    });
    return handleResponse(res);
  },

  async listAudit(): Promise<any[]> {
    const res = await fetch(`${API_BASE_URL}/api/audit`, {
      headers: getAuthHeaders()
    });
    return handleResponse(res);
  }
};
