import { apiJson } from "@/lib/apiClient";
import type { ZaloFormState } from "./zaloUpdatePayload";

export type SecretStatus = { configured: boolean; preview?: string | null };
export type PlainStatus = { configured: boolean; value?: string | null };

export type ZaloOaSignatureHealth = {
  last_status: "verified" | "mismatched" | null;
  last_ts: number | null;
  last_mismatch_ts: number | null;
  consec_failures: number | null;
};

export type ZaloSettings = {
  zalo_bot_token: SecretStatus;
  zalo_bot_webhook_secret: SecretStatus;
  zalo_oa_app_id: PlainStatus;
  zalo_oa_secret_key: SecretStatus;
  zalo_oa_access_token: SecretStatus;
  zalo_oa_refresh_token: SecretStatus;
  zalo_bot_api_base: string;
  zalo_oa_api_base: string;
  zalo_oa_webhook_signature: ZaloOaSignatureHealth | null;
};

export type LlmProvider = "minimax" | "openrouter" | "custom";

/** Last real-probe outcome for one provider (persisted server-side). */
export type ProviderTestStatus = {
  ok: boolean;
  latency_ms: number | null;
  tested_at: number;
  error: string | null;
};

/** Uniform result of POST /{provider}/test for all three providers. */
export type ProviderTestResult = {
  configured: boolean;
  missing: string[];
  ok: boolean;
  latency_ms: number | null;
  sample: string | null;
  error: string | null;
};

export type MinimaxSettings = {
  minimax_api_key: SecretStatus;
  minimax_base_url: string;
  minimax_agent_model: string;
  minimax_extractor_model: string;
  minimax_enable: boolean;
  llm_default_provider: LlmProvider;
  /** Operator-ranked spare order; the default provider always starts a turn. */
  llm_failover_order: LlmProvider[];
  last_test: ProviderTestStatus | null;
};

export type OpenRouterSettings = {
  openrouter_api_key: SecretStatus;
  openrouter_base_url: string;
  openrouter_agent_model: string;
  openrouter_extractor_model: string;
  openrouter_digest_model: string;
  openrouter_enable: boolean;
  llm_default_provider: LlmProvider;
  llm_failover_order: LlmProvider[];
  embedding_provider: "openrouter" | "gemini";
  embedding_gemini_api_key: SecretStatus;
  last_test: ProviderTestStatus | null;
};

export type CustomLlmSettings = {
  custom_llm_api_key: SecretStatus;
  custom_llm_base_url: string;
  custom_llm_agent_model: string;
  custom_llm_fast_model: string;
  custom_llm_label: string;
  custom_llm_enable: boolean;
  /** True only when enabled AND key + base URL + agent model are all present. */
  custom_llm_usable: boolean;
  llm_default_provider: LlmProvider;
  llm_failover_order: LlmProvider[];
  last_test: ProviderTestStatus | null;
};

export type JevSettings = {
  jev_api_key: SecretStatus;
  jev_model: string;
  jev_enable: boolean;
  /** True only when enabled AND the TypeSafe API key is present. */
  jev_usable: boolean;
};

/**
 * TingTing password-reset integration: one deployment-wide API key sent as the
 * `auth_header` (X-API-Key) on every lookup/OTP request. `configured` is the
 * overall readiness flag; `api_key.configured` states the key itself.
 */
export type TingtingSettings = {
  api_key: SecretStatus;
  configured: boolean;
  base_url: string;
  auth_header: string;
  /**
   * Internal binding: the account key of the verified support OA. Set by the
   * backend when the credentials below check out; the settings page shows the
   * OA name/id instead of this key.
   */
  reset_oa_id: string;
  /**
   * The escalation hotline the bot quotes when it cannot help in-chat.
   * Admin-editable; seeded backend-side, so the field always shows a value.
   */
  hotline: string;
  /**
   * The Zalo OA that serves the resets. Payroll solely owns and rotates the
   * token pair (push + pull), so there is no credential status to show — only
   * the token's last update and the fixed ownership note.
   */
  oa_linked: boolean;
  oa_id: string;
  oa_name: string;
  oa_label: string;
  oa_verified_at: string | null;
  oa_last_checked_at: string | null;
  /** Reason from the last failed probe of the pre-payroll link flow ("" otherwise). */
  oa_last_error: string;
  /** When the payroll-owned access token last landed (push or pull), ISO. */
  oa_token_updated_at: string | null;
  /** Fixed label: the token is not an admin credential for this account. */
  oa_token_managed_note: string;
};

/**
 * PUT body. `api_key` is tri-state: omit to keep the stored value, send a
 * value to replace it. The OA's Zalo credentials are deliberately absent —
 * payroll owns and rotates the token pair.
 */
export type TingtingSettingsUpdate = {
  api_key?: string;
  reset_oa_id?: string;
  hotline?: string;
};

export type GeocoderSettings = {
  vietmap_api_key: SecretStatus;
  google_maps_api_key: SecretStatus;
};

/** Cadence of the candidate email digest (admin-editable schedule). */
export type EmailDigestFrequency = "daily" | "weekly";

export type EmailDigestSettings = {
  resend_api_key: SecretStatus;
  recipients: string[];
  frequency: EmailDigestFrequency;
  /** ICT "HH:MM" (minutes on :00/:30). Default 09:00 = 9am Vietnam. */
  send_time: string;
  /** False while the recipient list is empty — the whole feature is off. */
  enabled: boolean;
  last_sent_at: string | null;
};

/** PUT body. Omit `resend_api_key` to keep the stored value. */
export type EmailDigestSettingsUpdate = {
  resend_api_key?: string;
  recipients?: string[];
  frequency?: EmailDigestFrequency;
  send_time?: string;
  /** Admin on/off switch for the scheduled send; the test send ignores it. */
  enabled?: boolean;
};

/** Result of POST /email-digest/test (real pending digest, no state write). */
export type EmailDigestTestResult = {
  ok: boolean;
  configured: boolean;
  missing: string[];
  error: string | null;
  provider_id: string | null;
  candidate_count: number;
};

/** Cloudfone (CloudFone tổng đài) daily voice-transcript insights. */
export type CloudfoneSettings = {
  /** Spec 1.1 credentials — ServiceName + AuthUser in clear, AuthKey masked. */
  service_name: string;
  auth_user: string;
  auth_key: SecretStatus;
  recipients: string[];
  /** Optional caller ignore list: their calls stay out of the daily report and the AI. */
  ignore_phones: string[];
  /** False unless all three credentials AND the recipient list are both set. */
  enabled: boolean;
};

/** PUT body. Omit a credential to keep the stored value. */
export type CloudfoneSettingsUpdate = {
  service_name?: string;
  auth_user?: string;
  auth_key?: string;
  recipients?: string[];
  ignore_phones?: string[];
  enabled?: boolean;
};

/** Result of POST /cloudfone/test (a real GetCallLogs probe, one page of 5). */
export type CloudfoneTestResult = {
  ok: boolean;
  configured: boolean;
  missing: string[];
  latency_ms: number | null;
  error: string | null;
};

/** One stored voice-call transcript row (admin list projection). */
export type CloudfoneTranscriptSummary = {
  call_id: string;
  day: string;
  started_at: string;
  caller: string;
  talk_seconds: number;
  transcript_preview: string;
  created_at: string;
};

/** The list projection plus the full transcript text. */
export type CloudfoneTranscriptDetail = CloudfoneTranscriptSummary & {
  transcript: string;
};

export type CloudfoneTranscriptPage = {
  items: CloudfoneTranscriptSummary[];
  total: number;
  page: number;
  page_size: number;
  /** How far the system got with the requested day (null without a day filter). */
  day_state?: CloudfoneTranscriptDayState | null;
};

/**
 * The inspected-day marker.
 *
 * `unchecked` — the day was never fetched from Cloudfone, so the viewer
 * fetches it on demand. `checked` — the day is known (it was fetched; it may
 * hold nothing). `error` — the fetch failed, so a later attempt may retry.
 */
export type CloudfoneTranscriptDayState = {
  day: string;
  status: "unchecked" | "checked" | "error";
  call_count: number;
  recordable_count: number;
  transcript_count: number;
  checked_at: string | null;
  error: string | null;
};

/** Outcome of an on-demand day fetch. */
export type CloudfoneTranscriptBackfill = {
  day: string;
  status: "checked" | "skipped" | "unconfigured" | "failed";
  calls: number;
  recordable: number;
  transcripts: number;
  added: number;
  remaining: number;
  message: string | null;
};

/** Filters for the transcripts list; omitted keys mean "no filter". */
export type CloudfoneTranscriptQuery = {
  /** ISO call day (YYYY-MM-DD). */
  day?: string;
  /** Phone-number fragment. */
  caller?: string;
  page?: number;
  page_size?: number;
};

/** PUT body. Omit a key to keep the stored value. */
export type GeocoderSettingsUpdate = {
  vietmap_api_key?: string;
  google_maps_api_key?: string;
};

export type ZaloChannelTestResult = {
  configured: boolean;
  connected: boolean;
  missing: string[];
  errors: string[];
  oa_secret_valid?: boolean | null;
  oa_refresh_ok?: boolean | null;
  oa_token_expired?: boolean | null;
};

export type IntegrationConfigTestResult = {
  configured: boolean;
  missing: string[];
};

export type FacebookAccountStatus = {
  /** Full Page id (unmasked; contract: additive). Key for per-Page routes. */
  page_id: string;
  page_id_suffix: string;
  label: string;
  status: "ACTIVE" | "INACTIVE";
  /** Operator pause switch: Page connected + messages received, bot silent. */
  bot_paused?: boolean;
};

/** Per-Page Project assignment list (GET /facebook/pages/{page_id}/projects). */
export type FacebookPageProjects = {
  page_id: string;
  assignments: Array<{
    project_id: string;
    project_slug?: string;
  }>;
};

export type FacebookIntegrationStatus = {
  enabled: boolean;
  accounts: FacebookAccountStatus[];
};

export type FacebookOAuthStart = {
  authorization_url: string;
};

export type FacebookPage = {
  id: string;
  name: string;
};

export type FacebookPageList = {
  pages: FacebookPage[];
  /** All currently-active Pages (contract: active_page_id is removed). */
  active_page_ids: string[];
};

export type FacebookOAuthCompleteRequest = {
  flow_id: string;
  page_id: string;
  /** Replace-all assignment set, applied atomically with activation (D1). */
  project_ids?: string[];
};

export type FacebookChannelTest = {
  healthy: boolean;
  error: string | null;
  // null/undefined = subscription lookup not run; false = app not subscribed.
  app_subscribed?: boolean | null;
};

export type FacebookCredentials = {
  facebook_app_id: PlainStatus;
  facebook_app_secret: SecretStatus;
  facebook_login_config_id: PlainStatus;
  facebook_webhook_verify_token: SecretStatus;
};

export type FacebookCredentialsReveal = {
  facebook_app_secret: string | null;
  facebook_webhook_verify_token: string | null;
};

export type FacebookCredentialsUpdate = {
  facebook_app_id?: string;
  facebook_app_secret?: string;
  facebook_login_config_id?: string;
  facebook_webhook_verify_token?: string;
};

const ADMIN_INTEGRATIONS_BASE_PATH = "/api/v1/admin/integrations";

const getFacebookOAuthPagesPath = (flowId: string): string =>
  `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/oauth/pages?flow_id=${encodeURIComponent(flowId)}`;

export const zaloIntegrationGateway = {
  loadZaloSettings: async (): Promise<ZaloSettings> =>
    apiJson<ZaloSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/zalo`),

  loadMinimaxSettings: async (): Promise<MinimaxSettings> =>
    apiJson<MinimaxSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/minimax`),

  loadOpenRouterSettings: async (): Promise<OpenRouterSettings> =>
    apiJson<OpenRouterSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/openrouter`),

  loadCustomLlmSettings: async (): Promise<CustomLlmSettings> =>
    apiJson<CustomLlmSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/custom-llm`),

  loadJevSettings: async (): Promise<JevSettings> =>
    apiJson<JevSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/jev`),

  saveZaloSettings: async (
    body: Partial<ZaloFormState>,
  ): Promise<ZaloSettings> =>
    apiJson<ZaloSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/zalo`, {
      method: "PUT",
      body,
    }),

  saveMinimaxSettings: async (
    body: Partial<{
      minimax_api_key: string;
      minimax_enable: boolean;
      llm_default_provider: LlmProvider;
      llm_failover_order: LlmProvider[];
    }>,
  ): Promise<MinimaxSettings> =>
    apiJson<MinimaxSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/minimax`, {
      method: "PUT",
      body,
    }),

  saveOpenRouterSettings: async (
    body: Partial<{
      openrouter_api_key: string;
      openrouter_enable: boolean;
      openrouter_agent_model: string;
      openrouter_extractor_model: string;
      openrouter_digest_model: string;
      llm_default_provider: LlmProvider;
      embedding_provider: "openrouter" | "gemini";
      embedding_gemini_api_key: string;
    }>,
  ): Promise<OpenRouterSettings> =>
    apiJson<OpenRouterSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/openrouter`, {
      method: "PUT",
      body,
    }),

  testBotConnection: async (): Promise<ZaloChannelTestResult> =>
    apiJson<ZaloChannelTestResult>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/zalo/bot/test`,
      { method: "POST" },
    ),

  testOaConnection: async (): Promise<ZaloChannelTestResult> =>
    apiJson<ZaloChannelTestResult>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/zalo/oa/test`,
      { method: "POST" },
    ),

  testMinimaxConnection: async (): Promise<ProviderTestResult> =>
    apiJson<ProviderTestResult>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/minimax/test`,
      { method: "POST" },
    ),

  testOpenRouterConnection: async (): Promise<ProviderTestResult> =>
    apiJson<ProviderTestResult>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/openrouter/test`,
      { method: "POST" },
    ),

  saveCustomLlmSettings: async (
    body: Partial<{
      custom_llm_api_key: string;
      custom_llm_base_url: string;
      custom_llm_agent_model: string;
      custom_llm_enable: boolean;
      llm_default_provider: LlmProvider;
    }>,
  ): Promise<CustomLlmSettings> =>
    apiJson<CustomLlmSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/custom-llm`, {
      method: "PUT",
      body,
    }),

  testCustomLlmConnection: async (
    body?: Partial<{
      custom_llm_api_key: string;
      custom_llm_base_url: string;
      custom_llm_agent_model: string;
    }>,
  ): Promise<ProviderTestResult> =>
    apiJson<ProviderTestResult>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/custom-llm/test`,
      { method: "POST", body: body ?? {} },
    ),

  saveJevSettings: async (
    body: Partial<{
      jev_api_key: string;
      jev_model: string;
      jev_enable: boolean;
    }>,
  ): Promise<JevSettings> =>
    apiJson<JevSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/jev`, {
      method: "PUT",
      body,
    }),

  testJevConnection: async (): Promise<ProviderTestResult> =>
    apiJson<ProviderTestResult>(`${ADMIN_INTEGRATIONS_BASE_PATH}/jev/test`, {
      method: "POST",
    }),

  loadTingtingSettings: async (): Promise<TingtingSettings> =>
    apiJson<TingtingSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/tingting`),

  saveTingtingSettings: async (
    body: TingtingSettingsUpdate,
  ): Promise<TingtingSettings> =>
    apiJson<TingtingSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/tingting`, {
      method: "PUT",
      body,
    }),

  loadGeocoderSettings: async (): Promise<GeocoderSettings> =>
    apiJson<GeocoderSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/geocoder`),

  saveGeocoderSettings: async (
    body: GeocoderSettingsUpdate,
  ): Promise<GeocoderSettings> =>
    apiJson<GeocoderSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/geocoder`, {
      method: "PUT",
      body,
    }),

  loadEmailDigestSettings: async (): Promise<EmailDigestSettings> =>
    apiJson<EmailDigestSettings>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/email-digest`,
    ),

  saveEmailDigestSettings: async (
    body: EmailDigestSettingsUpdate,
  ): Promise<EmailDigestSettings> =>
    apiJson<EmailDigestSettings>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/email-digest`,
      { method: "PUT", body },
    ),

  testEmailDigest: async (toEmail: string): Promise<EmailDigestTestResult> =>
    apiJson<EmailDigestTestResult>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/email-digest/test`,
      { method: "POST", body: { to_email: toEmail } },
    ),

  loadCloudfoneSettings: async (): Promise<CloudfoneSettings> =>
    apiJson<CloudfoneSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/cloudfone`),

  saveCloudfoneSettings: async (
    body: CloudfoneSettingsUpdate,
  ): Promise<CloudfoneSettings> =>
    apiJson<CloudfoneSettings>(`${ADMIN_INTEGRATIONS_BASE_PATH}/cloudfone`, {
      method: "PUT",
      body,
    }),

  /** Probe the CloudFone credentials (typed values first, stored otherwise). */
  testCloudfoneConnection: async (
    body?: CloudfoneSettingsUpdate,
  ): Promise<CloudfoneTestResult> =>
    apiJson<CloudfoneTestResult>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/cloudfone/test`,
      {
        method: "POST",
        body: body ?? {},
      },
    ),

  /** Stored call transcripts for the admin viewer, newest call first. */
  listCloudfoneTranscripts: async (
    query: CloudfoneTranscriptQuery = {},
  ): Promise<CloudfoneTranscriptPage> => {
    const params = new URLSearchParams();
    if (query.day) params.set("day", query.day);
    if (query.caller) params.set("caller", query.caller);
    if (query.page != null) params.set("page", String(query.page));
    if (query.page_size != null) {
      params.set("page_size", String(query.page_size));
    }
    const search = params.toString();
    return apiJson<CloudfoneTranscriptPage>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/cloudfone/transcripts${
        search ? `?${search}` : ""
      }`,
    );
  },

  /** One transcript by vendor call id (full text). */
  loadCloudfoneTranscript: async (
    callId: string,
  ): Promise<CloudfoneTranscriptDetail> =>
    apiJson<CloudfoneTranscriptDetail>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/cloudfone/transcripts/${encodeURIComponent(
        callId,
      )}`,
    ),

  /**
   * Fetch one call day from Cloudfone on demand and store its transcripts.
   *
   * The daily pass only covers the previous day, so an older day the admin
   * opens would otherwise show an empty table. A day the system already
   * checked is skipped server-side unless `force` is set.
   */
  backfillCloudfoneTranscripts: async (body: {
    day: string;
    force?: boolean;
  }): Promise<CloudfoneTranscriptBackfill> =>
    apiJson<CloudfoneTranscriptBackfill>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/cloudfone/transcripts/backfill`,
      { method: "POST", body },
    ),
} as const;

export const facebookIntegrationGateway = {
  loadStatus: async (): Promise<FacebookIntegrationStatus> =>
    apiJson<FacebookIntegrationStatus>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook`,
    ),

  loadCredentials: async (): Promise<FacebookCredentials> =>
    apiJson<FacebookCredentials>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/credentials`,
    ),

  // Plaintext secrets for an admin re-registering the webhook on Meta. Kept
  // out of the cached credentials query so the values are fetched only on an
  // explicit reveal and never linger in the query cache.
  revealCredentials: async (): Promise<FacebookCredentialsReveal> =>
    apiJson<FacebookCredentialsReveal>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/credentials/reveal`,
      { method: "POST" },
    ),

  saveCredentials: async (
    body: FacebookCredentialsUpdate,
  ): Promise<FacebookCredentials> =>
    apiJson<FacebookCredentials>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/credentials`,
      { method: "PUT", body },
    ),

  loadOAuthPages: async (flowId: string): Promise<FacebookPageList> =>
    apiJson<FacebookPageList>(getFacebookOAuthPagesPath(flowId)),

  startOAuth: async (): Promise<FacebookOAuthStart> =>
    apiJson<FacebookOAuthStart>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/oauth/start`,
      { method: "POST" },
    ),

  completeOAuth: async (
    body: FacebookOAuthCompleteRequest,
  ): Promise<FacebookAccountStatus> =>
    apiJson<FacebookAccountStatus>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/oauth/complete`,
      { method: "POST", body },
    ),

  testConnection: async (): Promise<FacebookChannelTest> =>
    apiJson<FacebookChannelTest>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/test`,
      {
        method: "POST",
      },
    ),

  /**
   * Page↔Project assignment surface (multi-Page contract). Keyed by the full,
   * unmasked `page_id` exposed by GET /facebook.
   */
  loadPageProjects: async (pageId: string): Promise<FacebookPageProjects> =>
    apiJson<FacebookPageProjects>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/pages/${encodeURIComponent(pageId)}/projects`,
    ),

  /** Replace-all save for the per-Page multi-select editor. */
  setPageProjects: async (
    pageId: string,
    projectIds: string[],
  ): Promise<FacebookPageProjects> =>
    apiJson<FacebookPageProjects>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/pages/${encodeURIComponent(pageId)}/projects`,
      { method: "PUT", body: { project_ids: projectIds } },
    ),

  /** Disconnect one Page; the legacy single-Page behavior needs no param. */
  disconnectPage: async (pageId: string): Promise<FacebookAccountStatus> =>
    apiJson<FacebookAccountStatus>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook?page_id=${encodeURIComponent(pageId)}`,
      { method: "DELETE" },
    ),

  /**
   * Pause or resume the bot on one Page. Paused = the Page stays connected and
   * every candidate message is still received, but the bot sends nothing.
   */
  setBotPause: async (
    pageId: string,
    paused: boolean,
  ): Promise<FacebookAccountStatus> =>
    apiJson<FacebookAccountStatus>(
      `${ADMIN_INTEGRATIONS_BASE_PATH}/facebook/pages/${encodeURIComponent(pageId)}/bot-pause`,
      { method: "POST", body: { paused } },
    ),
} as const;
