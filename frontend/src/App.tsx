import { FormEvent, useEffect, useMemo, useState } from 'react'
import {
  Activity,
  BarChart3,
  Bot,
  Database,
  Download,
  FileClock,
  FileSearch,
  FolderSearch,
  Image as ImageIcon,
  LogOut,
  Plus,
  RefreshCw,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Trash2,
  Users,
} from 'lucide-react'
import { api, downloadApi, User } from './api'

type Summary = {
  organization_name: string
  total_users: number
  active_users: number
  google_connections: number
  audit_events: number
  tracked_drive_items: number
  deletion_footprints: number
}

type GoogleStatus = {
  connected: boolean
  google_email?: string
  scopes: string[]
  updated_at?: string
  consent_persisted: boolean
  tracking_started_at?: string
  last_synced_at?: string
}

type Branding = {
  app_name: string
  tagline: string
  logo_data_url?: string
  accent_color: string
  product_creator: string
}

type DriveOwner = { displayName?: string; emailAddress?: string }

type DriveFile = {
  id: string
  name: string
  mimeType: string
  createdTime?: string
  modifiedTime?: string
  webViewLink?: string
  size?: string
  shared?: boolean
  sharedWithMeTime?: string
  driveId?: string
  parents?: string[]
  owners?: DriveOwner[]
  sharingUser?: DriveOwner
  lastModifyingUser?: DriveOwner
  ownedByMe?: boolean
  trashed?: boolean
  aiMetadata?: {
    category?: string
    subject?: string
    topic?: string
    subtopic?: string
    language?: string
    grade?: string
    tags?: string[]
  }
}

type DriveSearchResponse = {
  files: DriveFile[]
  next_page_token?: string
  incomplete_search: boolean
  search_strategy: 'name' | 'full_text'
  sort_applied: boolean
}

type DriveLedger = {
  id: number
  file_id: string
  name?: string
  mime_type?: string
  owner_snapshot: DriveOwner[]
  created_time?: string
  modified_time?: string
  status: string
  source: string
  restore_possible?: boolean
  first_seen_at: string
  last_seen_at: string
  removed_detected_at?: string
  details: Record<string, unknown>
}

type AIAction = { type: 'none' | 'download' | 'scope_upgrade' | 'index_content'; label?: string; url?: string; format?: string }
type AICitation = { file_id: string; file_name: string; location: string }

type AIResponse = {
  answer: string
  language: string
  source: string
  next_capability?: string
  results: DriveFile[]
  total_matches?: number
  suggestions: string[]
  data_freshness?: string
  query_plan: Record<string, unknown>
  citations: AICitation[]
  action: AIAction
}

type AIMessage = {
  role: 'user' | 'assistant'
  text: string
  results?: DriveFile[]
  suggestions?: string[]
  citations?: AICitation[]
  action?: AIAction
}

type AnalyticsBucket = { label: string; count: number }
type SmartAnalytics = {
  categories: AnalyticsBucket[]
  subjects: AnalyticsBucket[]
  topics: AnalyticsBucket[]
  languages: AnalyticsBucket[]
  months: AnalyticsBucket[]
  indexed_files: number
  metadata_files: number
}
type ContentIndexStatus = { indexed: number; failed: number; pending: number; total_supported: number; scope_upgrade_required: boolean }

type ViewName = 'overview' | 'assistant' | 'search' | 'analytics' | 'ledger' | 'users' | 'settings'

type SearchFilters = {
  query: string
  search_mode: 'name' | 'full_text' | 'name_or_text'
  file_type: string
  created_after: string
  created_before: string
  modified_after: string
  modified_before: string
  shared_with_me: boolean
  owned_by_me: boolean
  include_trashed: boolean
  sort_by: string
}

const DEFAULT_FILTERS: SearchFilters = {
  query: '',
  search_mode: 'name_or_text',
  file_type: 'all',
  created_after: '',
  created_before: '',
  modified_after: '',
  modified_before: '',
  shared_with_me: false,
  owned_by_me: false,
  include_trashed: false,
  sort_by: 'created_desc',
}

const DEFAULT_BRANDING: Branding = {
  app_name: 'Next Toppers AI Workspace',
  tagline: 'Permission-aware Drive intelligence',
  accent_color: '#6d5dfc',
  product_creator: 'Sagar Kerhalkar',
}

const VIEW_META: Record<ViewName, { eyebrow: string; title: string; description: string }> = {
  overview: { eyebrow: 'COMMAND CENTRE', title: 'Workspace overview', description: 'Live access, inventory and governance status.' },
  assistant: { eyebrow: 'MULTILINGUAL INTELLIGENCE', title: 'AI Assistant', description: 'Ask naturally in English, Hindi, Hinglish, Marathi or Sanskrit.' },
  search: { eyebrow: 'PERMISSION-AWARE DISCOVERY', title: 'Drive Search', description: 'Search, filter, classify and export authorised Drive content.' },
  analytics: { eyebrow: 'ORGANISATION INTELLIGENCE', title: 'Analytics', description: 'Understand storage, activity, sharing and content trends.' },
  ledger: { eyebrow: 'IMMUTABLE FOOTPRINT', title: 'Removal tracking', description: 'Preserve last-known metadata for removals and access loss.' },
  users: { eyebrow: 'ACCESS GOVERNANCE', title: 'Users & roles', description: 'Control delegated access without exceeding authority.' },
  settings: { eyebrow: 'WHITE-LABEL EXPERIENCE', title: 'Branding', description: 'Shape the product identity seen by your organisation.' },
}

function Login({ onLogin }: { onLogin: (user: User) => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const result = await api<{ access_token: string; user: User }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      })
      localStorage.setItem('ai-drive-token', result.access_token)
      onLogin(result.user)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="login-shell">
      <section className="login-visual">
        <div className="orb orb-one" />
        <div className="orb orb-two" />
        <div className="brand-mark"><Sparkles size={25} /></div>
        <p className="eyebrow">SECURE ORGANISATION AI</p>
        <h1>Drive knowledge, governed beautifully.</h1>
        <p className="lead">Search, understand, export, govern and audit organisation knowledge without bypassing access controls.</p>
        <div className="feature-grid">
          <div className="feature-row"><ShieldCheck /> Tenant isolation</div>
          <div className="feature-row"><FileSearch /> Drive-grounded discovery</div>
          <div className="feature-row"><Activity /> Removal footprint</div>
        </div>
      </section>
      <section className="login-panel">
        <form className="card login-card float-card" onSubmit={submit}>
          <p className="eyebrow">NEXT TOPPERS AI WORKSPACE</p>
          <h2>Welcome back</h2>
          <p className="muted">Sign in to your secure workspace.</p>
          <label>Email<input type="email" value={email} onChange={event => setEmail(event.target.value)} required autoFocus /></label>
          <label>Password<input type="password" value={password} onChange={event => setPassword(event.target.value)} required /></label>
          {error && <div className="error">{error}</div>}
          <button className="primary" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        </form>
      </section>
    </main>
  )
}

function formatBytes(value?: string): string {
  if (!value) return '—'
  const bytes = Number(value)
  if (!Number.isFinite(bytes)) return '—'
  if (bytes < 1024) return `${bytes} B`
  const units = ['KB', 'MB', 'GB', 'TB']
  let current = bytes / 1024
  let unitIndex = 0
  while (current >= 1024 && unitIndex < units.length - 1) {
    current /= 1024
    unitIndex += 1
  }
  return `${current.toFixed(current >= 10 ? 1 : 2)} ${units[unitIndex]}`
}

function formatDate(value?: string): string {
  if (!value) return '—'
  return new Date(value).toLocaleString('en-IN', {
    day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit',
  })
}

function friendlyType(mimeType: string): string {
  const mappings: Record<string, string> = {
    'application/vnd.google-apps.folder': 'Folder',
    'application/vnd.google-apps.document': 'Google Doc',
    'application/vnd.google-apps.spreadsheet': 'Google Sheet',
    'application/vnd.google-apps.presentation': 'Google Slides',
    'application/pdf': 'PDF',
    'text/csv': 'CSV',
    'application/zip': 'ZIP archive',
  }
  if (mappings[mimeType]) return mappings[mimeType]
  if (mimeType.startsWith('image/')) return 'Image'
  if (mimeType.startsWith('video/')) return 'Video'
  if (mimeType.startsWith('audio/')) return 'Audio'
  return mimeType
}

function Dashboard({ user, onLogout }: { user: User; onLogout: () => void }) {
  const [activeView, setActiveView] = useState<ViewName>('overview')
  const [summary, setSummary] = useState<Summary | null>(null)
  const [google, setGoogle] = useState<GoogleStatus | null>(null)
  const [branding, setBranding] = useState<Branding>(DEFAULT_BRANDING)
  const [users, setUsers] = useState<User[]>([])
  const [recentFiles, setRecentFiles] = useState<DriveFile[]>([])
  const [ledger, setLedger] = useState<DriveLedger[]>([])
  const [message, setMessage] = useState('')
  const [newUser, setNewUser] = useState({ email: '', full_name: '', password: '', role: 'user' })
  const [filters, setFilters] = useState<SearchFilters>(DEFAULT_FILTERS)
  const [searchResults, setSearchResults] = useState<DriveFile[]>([])
  const [nextPageToken, setNextPageToken] = useState<string | undefined>()
  const [searchBusy, setSearchBusy] = useState(false)
  const [exportBusy, setExportBusy] = useState(false)
  const [searchPerformed, setSearchPerformed] = useState(false)
  const [incompleteSearch, setIncompleteSearch] = useState(false)
  const [aiPrompt, setAiPrompt] = useState('')
  const [aiHistory, setAiHistory] = useState<AIMessage[]>([])
  const [aiBusy, setAiBusy] = useState(false)
  const [smartAnalytics, setSmartAnalytics] = useState<SmartAnalytics | null>(null)
  const [contentIndex, setContentIndex] = useState<ContentIndexStatus | null>(null)
  const [indexBusy, setIndexBusy] = useState(false)

  const canManage = useMemo(() => ['super_admin', 'org_admin'].includes(user.role), [user.role])
  const activeMeta = VIEW_META[activeView]

  async function loadDashboard() {
    setMessage('')
    try {
      const [summaryResult, googleResult, brandingResult] = await Promise.all([
        api<Summary>('/admin/summary'),
        api<GoogleStatus>('/google/status'),
        api<Branding>('/admin/branding'),
      ])
      setSummary(summaryResult)
      setGoogle(googleResult)
      setBranding(brandingResult)
      document.documentElement.style.setProperty('--accent', brandingResult.accent_color)
      if (canManage) setUsers(await api<User[]>('/admin/users'))
      try { setSmartAnalytics(await api<SmartAnalytics>('/intelligence/analytics')) } catch { setSmartAnalytics(null) }
      try { setContentIndex(await api<ContentIndexStatus>('/intelligence/status')) } catch { setContentIndex(null) }
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Could not load dashboard')
    }
  }

  useEffect(() => { loadDashboard() }, [])

  async function connectGoogle(force = false) {
    try {
      const result = await api<{ authorization_url: string }>(`/google/authorization-url?force_consent=${force}`, { method: 'POST' })
      window.location.href = result.authorization_url
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Google connection failed')
    }
  }

  async function loadRecentFiles() {
    try {
      setMessage('')
      setRecentFiles(await api<DriveFile[]>('/google/files?page_size=50'))
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Could not load files')
    }
  }

  function buildSearchParams(pageToken?: string): URLSearchParams {
    const params = new URLSearchParams()
    if (filters.query.trim()) params.set('query', filters.query.trim())
    params.set('search_mode', filters.search_mode)
    params.set('file_type', filters.file_type)
    params.set('sort_by', filters.sort_by)
    params.set('page_size', '25')
    params.set('shared_with_me', String(filters.shared_with_me))
    params.set('owned_by_me', String(filters.owned_by_me))
    params.set('include_trashed', String(filters.include_trashed))
    if (filters.created_after) params.set('created_after', `${filters.created_after}T00:00:00Z`)
    if (filters.created_before) params.set('created_before', `${filters.created_before}T23:59:59Z`)
    if (filters.modified_after) params.set('modified_after', `${filters.modified_after}T00:00:00Z`)
    if (filters.modified_before) params.set('modified_before', `${filters.modified_before}T23:59:59Z`)
    if (pageToken) params.set('page_token', pageToken)
    return params
  }

  async function runSearch(event?: FormEvent, pageToken?: string) {
    event?.preventDefault()
    if (filters.shared_with_me && filters.owned_by_me) {
      setMessage('Choose either “Shared with me” or “Owned by me”, not both.')
      return
    }
    setSearchBusy(true)
    if (!pageToken) {
      setSearchResults([])
      setNextPageToken(undefined)
      setIncompleteSearch(false)
      setSearchPerformed(false)
    }
    setMessage(pageToken ? 'Loading the next 25 results…' : 'Searching names first, then indexed content only when needed…')
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 45_000)
    try {
      const result = await api<DriveSearchResponse>(
        `/google/search?${buildSearchParams(pageToken).toString()}`,
        { signal: controller.signal },
      )
      setSearchResults(current => pageToken ? [...current, ...result.files] : result.files)
      setNextPageToken(result.next_page_token)
      setIncompleteSearch(result.incomplete_search)
      setSearchPerformed(true)
      const strategy = result.search_strategy === 'name' ? 'filename match' : 'indexed-content fallback'
      const orderNote = result.sort_applied ? '' : ' Indexed-content results use Google relevance order.'
      setMessage(result.files.length
        ? `Loaded ${result.files.length} ${strategy} result${result.files.length === 1 ? '' : 's'}.${orderNote}`
        : 'No matching items found. Try fewer words, a spelling variation, or Name only search.')
    } catch (err) {
      if (!pageToken) {
        setSearchResults([])
        setNextPageToken(undefined)
        setSearchPerformed(true)
      }
      const detail = err instanceof Error ? err.message : 'Drive search failed'
      setMessage(detail.includes('aborted') ? 'Search timed out after 45 seconds. Use fewer filters or a shorter search phrase.' : detail)
    } finally {
      window.clearTimeout(timeout)
      setSearchBusy(false)
    }
  }

  async function exportInventory(format: 'xlsx' | 'pdf' | 'csv') {
    if (filters.shared_with_me && filters.owned_by_me) {
      setMessage('Choose either “Shared with me” or “Owned by me” before exporting.')
      return
    }
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 300_000)
    setExportBusy(true)
    try {
      setMessage(`Preparing complete ${format.toUpperCase()} report. Large Drives can take several minutes…`)
      const params = buildSearchParams()
      params.delete('page_size')
      params.set('format', format)
      await downloadApi(`/google/export?${params.toString()}`, { signal: controller.signal })
      setMessage(`${format.toUpperCase()} report downloaded.`)
    } catch (err) {
      const detail = err instanceof Error ? err.message : 'Report download failed'
      setMessage(detail.includes('aborted') ? 'Report generation exceeded five minutes. Apply a date or file-type filter and retry.' : detail)
    } finally {
      window.clearTimeout(timeout)
      setExportBusy(false)
    }
  }

  async function syncChanges() {
    try {
      setMessage('Synchronising Drive change footprint…')
      const result = await api<{ initialized: boolean; processed_changes: number; removed_or_inaccessible_items: number }>('/google/sync-changes', { method: 'POST' })
      setGoogle(await api<GoogleStatus>('/google/status'))
      setSummary(await api<Summary>('/admin/summary'))
      setLedger(await api<DriveLedger[]>('/admin/drive-ledger?limit=500'))
      setMessage(result.initialized ? 'Drive footprint baseline created. Future removals will now be tracked.' : `Synced ${result.processed_changes} changes; ${result.removed_or_inaccessible_items} removals or access losses detected.`)
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Change sync failed')
    }
  }

  async function loadLedger() {
    try {
      setLedger(await api<DriveLedger[]>('/admin/drive-ledger?limit=500'))
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Could not load Drive footprint')
    }
  }

  async function createUser(event: FormEvent) {
    event.preventDefault()
    try {
      await api<User>('/admin/users', {
        method: 'POST',
        body: JSON.stringify({ ...newUser, custom_permissions: [], must_change_password: true }),
      })
      setNewUser({ email: '', full_name: '', password: '', role: 'user' })
      setUsers(await api<User[]>('/admin/users'))
      setMessage('User created successfully.')
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Could not create user')
    }
  }

  async function submitAI(event: FormEvent) {
    event.preventDefault()
    const prompt = aiPrompt.trim()
    if (!prompt) return
    setAiHistory(history => [...history, { role: 'user', text: prompt }])
    setAiPrompt('')
    setAiBusy(true)
    try {
      const result = await api<AIResponse>('/ai/chat', { method: 'POST', body: JSON.stringify({ message: prompt }) })
      setAiHistory(history => [...history, { role: 'assistant', text: result.answer, results: result.results, suggestions: result.suggestions, citations: result.citations, action: result.action }])
    } catch (err) {
      setAiHistory(history => [...history, { role: 'assistant', text: err instanceof Error ? err.message : 'AI request failed' }])
    } finally {
      setAiBusy(false)
    }
  }

  async function buildContentIndex() {
    setIndexBusy(true)
    setMessage('Indexing the next batch of permitted documents…')
    try {
      const result = await api<ContentIndexStatus>('/intelligence/index?limit=10', { method: 'POST' })
      setContentIndex(result)
      setSmartAnalytics(await api<SmartAnalytics>('/intelligence/analytics'))
      setMessage(`Content index updated: ${result.indexed} indexed, ${result.failed} failed.`)
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Content indexing failed')
    } finally { setIndexBusy(false) }
  }

  async function runAIAction(action?: AIAction) {
    if (!action?.url) return
    if (action.type === 'download') {
      await downloadApi(action.url.replace('/api/v1', ''))
      setMessage(`${action.format?.toUpperCase() || 'Report'} downloaded from the AI request.`)
      return
    }
    if (action.type === 'scope_upgrade') {
      const result = await api<{ authorization_url: string }>('/google/authorization-url?force_consent=true', { method: 'POST' })
      window.location.href = result.authorization_url
      return
    }
    if (action.type === 'index_content') await buildContentIndex()
  }

  async function saveBranding(event: FormEvent) {
    event.preventDefault()
    try {
      const result = await api<Branding>('/admin/branding', { method: 'PUT', body: JSON.stringify(branding) })
      setBranding(result)
      document.documentElement.style.setProperty('--accent', result.accent_color)
      setMessage('Branding saved across the signed-in workspace.')
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Could not save branding')
    }
  }

  function handleLogo(file?: File) {
    if (!file) return
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) {
      setMessage('Logo must be PNG, JPEG, or WebP.')
      return
    }
    if (file.size > 512_000) {
      setMessage('Logo must be smaller than 500 KB.')
      return
    }
    const reader = new FileReader()
    reader.onload = () => setBranding(current => ({ ...current, logo_data_url: String(reader.result) }))
    reader.readAsDataURL(file)
  }

  const navItems: { id: ViewName; label: string; icon: JSX.Element }[] = [
    { id: 'overview', label: 'Overview', icon: <Activity size={17} /> },
    { id: 'assistant', label: 'AI Assistant', icon: <Bot size={17} /> },
    { id: 'search', label: 'Drive Search', icon: <FolderSearch size={17} /> },
    { id: 'analytics', label: 'Analytics', icon: <BarChart3 size={17} /> },
    { id: 'ledger', label: 'Removal Footprint', icon: <Trash2 size={17} /> },
    { id: 'users', label: 'Users', icon: <Users size={17} /> },
    ...(canManage ? [{ id: 'settings' as ViewName, label: 'Branding', icon: <Settings size={17} /> }] : []),
  ]

  return (
    <div className="app-shell">
      <div className="ambient ambient-one" aria-hidden="true" />
      <div className="ambient ambient-two" aria-hidden="true" />
      <aside>
        <div className="sidebar-brand">
          <div className="brand-mark small">{branding.logo_data_url ? <img src={branding.logo_data_url} alt="Organisation logo" /> : <Sparkles size={18} />}</div>
          <span>{branding.app_name}</span>
        </div>
        <nav>
          {navItems.map(item => (
            <button key={item.id} type="button" title={item.label} aria-label={item.label} className={activeView === item.id ? 'active' : ''} onClick={() => { setActiveView(item.id); setMessage(''); if (item.id === 'ledger') loadLedger() }}>
              {item.icon}{item.label}
            </button>
          ))}
        </nav>
        <button className="logout" onClick={onLogout}><LogOut size={16} /> Sign out</button>
      </aside>

      <main className="content">
        <header className="workspace-header">
          <div className="workspace-heading">
            <div className="workspace-breadcrumb"><span>{summary?.organization_name || 'Workspace'}</span><span>•</span><strong>{activeMeta.title}</strong></div>
            <p className="eyebrow">{activeMeta.eyebrow}</p>
            <h1>{activeView === 'overview' ? (summary?.organization_name || 'Loading…') : activeMeta.title}</h1>
            <p className="header-subtitle">{activeView === 'overview' ? branding.tagline : activeMeta.description}</p>
          </div>
          <div className="header-actions">
            <div className={`health-pill ${google?.connected ? 'online' : ''}`}><span className="health-dot" />{google?.connected ? 'Drive connected' : 'Drive offline'}</div>
            <div className="user-pill"><div>{user.full_name}</div><span>{user.role.replace('_', ' ')}</span></div>
          </div>
        </header>

        {message && <div className="notice">{message}</div>}

        {activeView === 'overview' && (
          <>
            <section className="metrics">
              <Metric icon={<Users />} label="Total users" value={summary?.total_users} />
              <Metric icon={<FolderSearch />} label="Drive connections" value={summary?.google_connections} />
              <Metric icon={<Database />} label="Tracked items" value={summary?.tracked_drive_items} />
              <Metric icon={<Trash2 />} label="Removal footprints" value={summary?.deletion_footprints} />
            </section>

            <section className="grid-two">
              <article className="card tilt-card">
                <div className="card-head"><div><p className="eyebrow">GOOGLE WORKSPACE</p><h2>One-time permission connection</h2></div><FolderSearch /></div>
                <p className="muted">Permissions and refresh token are stored encrypted. Normal use refreshes access automatically and does not ask again.</p>
                <div className={`status ${google?.connected ? 'ok' : ''}`}>
                  {google?.connected ? `Connected: ${google.google_email}` : 'Not connected'}
                  {google?.consent_persisted && <small>Consent saved securely · automatic refresh active</small>}
                </div>
                <div className="actions">
                  {!google?.connected && <button className="primary" onClick={() => connectGoogle(false)}>Connect Google Drive</button>}
                  {google?.connected && <button onClick={loadRecentFiles}>Load newest uploads</button>}
                  {google?.connected && <button onClick={() => setActiveView('search')}>Open Drive Search</button>}
                </div>
              </article>

              <article className="card tilt-card">
                <div className="card-head"><div><p className="eyebrow">PRODUCT TRUST</p><h2>Governed intelligence</h2></div><ShieldCheck /></div>
                <ul className="checklist">
                  <li>Organisation-scoped users and private AI profiles</li>
                  <li>Created/uploaded and modified timestamps</li>
                  <li>Excel, PDF and CSV inventory exports</li>
                  <li>Future removal/access-loss footprint from tracking start</li>
                  <li>Product vision attributed to {branding.product_creator}</li>
                </ul>
              </article>
            </section>

            {recentFiles.length > 0 && <section className="card"><div className="card-head"><div><p className="eyebrow">NEWEST DRIVE CONTENT</p><h2>Created / uploaded</h2></div><FileClock /></div><DriveResultsTable files={recentFiles} /></section>}
          </>
        )}

        {activeView === 'assistant' && (
          <section className="page-section">
            <div className="page-title"><div><p className="eyebrow">UNDERSTANDS YOUR LANGUAGE</p><h2>Universal AI Assistant</h2><div className="language-strip"><span>English</span><span>हिंदी</span><span>Hinglish</span><span>मराठी</span><span>संस्कृतम्</span></div></div><Bot size={25} /></div>
            <article className="card assistant-card">
              <div className="assistant-thread">
                {aiHistory.length === 0 && <div className="assistant-empty"><Sparkles /><h3>Ask naturally</h3><p>Try “Hi”, “What is my name?”, “Whose idea is this?”, or “Mujhe Kabir ke dohe ki PDF chahiye”.</p></div>}
                {aiHistory.map((item, index) => (
                  <div key={index} className={`chat-message ${item.role}`}>
                    <div className={`chat-bubble ${item.role}`}>{item.text}</div>
                    {item.results && item.results.length > 0 && (
                      <div className="ai-result-list">
                        {item.results.slice(0, 8).map(file => (
                          <a className="ai-result-card" key={file.id} href={file.webViewLink || '#'} target="_blank" rel="noreferrer">
                            <strong>{file.name}</strong>
                            <span>{friendlyType(file.mimeType)} · {file.owners?.[0]?.displayName || file.owners?.[0]?.emailAddress || 'Owner unavailable'}</span>
                            <div className="semantic-chips">{[file.aiMetadata?.subject, file.aiMetadata?.topic, file.aiMetadata?.grade, file.aiMetadata?.language].filter(Boolean).slice(0, 4).map(value => <em key={String(value)}>{value}</em>)}</div>
                            <small>Created/uploaded {formatDate(file.createdTime)}</small>
                          </a>
                        ))}
                      </div>
                    )}
                    {item.citations && item.citations.length > 0 && <div className="ai-citations">{item.citations.map((citation, citationIndex) => <span key={`${citation.file_id}-${citationIndex}`}>{citation.file_name} · {citation.location}</span>)}</div>}
                    {item.action && item.action.type !== 'none' && <button type="button" className="primary ai-action" onClick={() => runAIAction(item.action)}>{item.action.label || 'Continue'}</button>}
                    {item.suggestions && item.suggestions.length > 0 && (
                      <div className="ai-suggestions">
                        {item.suggestions.slice(0, 6).map(suggestion => (
                          <button type="button" key={suggestion} onClick={() => setAiPrompt(suggestion)}>{suggestion}</button>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
                {aiBusy && <div className="chat-bubble assistant typing">Searching your permitted Drive…</div>}
              </div>
              <form className="assistant-input" onSubmit={submitAI}>
                <input value={aiPrompt} onChange={event => setAiPrompt(event.target.value)} placeholder="Ask in English, Hindi, Hinglish, Marathi or Sanskrit…" maxLength={2000} />
                <button className="primary" disabled={aiBusy}>Ask AI</button>
              </form>
              <p className="microcopy">The assistant plans multilingual searches, understands month/year filters, can download filtered reports, and reads supported PDFs, Docs, Sheets and Slides after one-time content permission.</p>
            </article>
          </section>
        )}

        {activeView === 'search' && (
          <section className="page-section">
            <div className="page-title"><div><p className="eyebrow">COMPLETE DRIVE INVENTORY</p><h2>Search, sort and export</h2></div><Search size={25} /></div>
            {!google?.connected ? <EmptyConnect connect={() => connectGoogle(false)} /> : (
              <>
                <form className="card search-form" onSubmit={event => runSearch(event)}>
                  <label className="search-query">Search text<input value={filters.query} onChange={event => setFilters({ ...filters, query: event.target.value })} placeholder="File name, folder name, or indexed text" maxLength={200} /></label>
                  <div className="search-grid">
                    <label>Search in<select value={filters.search_mode} onChange={event => setFilters({ ...filters, search_mode: event.target.value as SearchFilters['search_mode'] })}><option value="name_or_text">Smart: name first, indexed text fallback</option><option value="name">Name only</option><option value="full_text">Indexed text only</option></select></label>
                    <label>File type<select value={filters.file_type} onChange={event => setFilters({ ...filters, file_type: event.target.value })}><option value="all">All types</option><option value="folder">Folders</option><option value="pdf">PDF</option><option value="document">Documents</option><option value="sheet">Sheets / Excel / CSV</option><option value="presentation">Presentations</option><option value="image">Images</option><option value="video">Videos</option><option value="audio">Audio</option><option value="archive">Archives</option></select></label>
                    <label>Created after<input type="date" value={filters.created_after} onChange={event => setFilters({ ...filters, created_after: event.target.value })} /></label>
                    <label>Created before<input type="date" value={filters.created_before} onChange={event => setFilters({ ...filters, created_before: event.target.value })} /></label>
                    <label>Modified after<input type="date" value={filters.modified_after} onChange={event => setFilters({ ...filters, modified_after: event.target.value })} /></label>
                    <label>Modified before<input type="date" value={filters.modified_before} onChange={event => setFilters({ ...filters, modified_before: event.target.value })} /></label>
                    <label>Sort<select value={filters.sort_by} onChange={event => setFilters({ ...filters, sort_by: event.target.value })}><option value="created_desc">Newest created/uploaded</option><option value="created_asc">Oldest created/uploaded</option><option value="modified_desc">Newest modified</option><option value="modified_asc">Oldest modified</option><option value="name">Name</option></select></label>
                    <label className="checkbox-row"><input type="checkbox" checked={filters.shared_with_me} onChange={event => setFilters({ ...filters, shared_with_me: event.target.checked, owned_by_me: event.target.checked ? false : filters.owned_by_me })} />Shared with me</label>
                    <label className="checkbox-row"><input type="checkbox" checked={filters.owned_by_me} onChange={event => setFilters({ ...filters, owned_by_me: event.target.checked, shared_with_me: event.target.checked ? false : filters.shared_with_me })} />Owned by me</label>
                    <label className="checkbox-row"><input type="checkbox" checked={filters.include_trashed} onChange={event => setFilters({ ...filters, include_trashed: event.target.checked })} />Include Trash</label>
                  </div>
                  <div className="search-actions">
                    <button className="primary" disabled={searchBusy}><Search size={16} />{searchBusy ? 'Searching…' : 'Search Drive'}</button>
                    <button type="button" className="secondary" onClick={() => { setFilters(DEFAULT_FILTERS); setSearchResults([]); setSearchPerformed(false) }}>Clear</button>
                    <button type="button" className="secondary" disabled={exportBusy} onClick={() => exportInventory('xlsx')}><Download size={15} />Excel</button>
                    <button type="button" className="secondary" disabled={exportBusy} onClick={() => exportInventory('pdf')}><Download size={15} />PDF</button>
                    <button type="button" className="secondary" disabled={exportBusy} onClick={() => exportInventory('csv')}><Download size={15} />CSV</button>
                  </div>
                </form>
                {searchPerformed && <article className="card search-results"><div className="card-head"><div><p className="eyebrow">SEARCH RESULTS</p><h2>{searchResults.length} items loaded</h2></div><FileSearch /></div>{incompleteSearch && <div className="warning">Google reported an incomplete multi-drive search. Narrow the filters.</div>}{searchResults.length > 0 ? <DriveResultsTable files={searchResults} /> : <div className="empty-state compact"><p>No matching items found.</p></div>}{nextPageToken && <div className="load-more"><button className="secondary" disabled={searchBusy} onClick={() => runSearch(undefined, nextPageToken)}>Load more</button></div>}</article>}
              </>
            )}
          </section>
        )}

        {activeView === 'analytics' && (
          <section className="page-section">
            <div className="page-title"><div><p className="eyebrow">CONTENT INTELLIGENCE</p><h2>Organisation insights</h2><p className="muted">Metadata analytics are immediate; content-based labels improve as the index grows.</p></div><BarChart3 size={25} /></div>
            <section className="metrics"><Metric icon={<Database />} label="Drive items" value={smartAnalytics?.metadata_files ?? summary?.tracked_drive_items} /><Metric icon={<FileSearch />} label="Content indexed" value={smartAnalytics?.indexed_files} /><Metric icon={<Activity />} label="Audit events" value={summary?.audit_events} /><Metric icon={<Trash2 />} label="Removal footprints" value={summary?.deletion_footprints} /></section>
            <article className="card index-banner"><div><h3>Content intelligence index</h3><p className="muted">{contentIndex?.scope_upgrade_required ? 'Reconnect Google once to add read-only content permission.' : `${contentIndex?.indexed ?? 0} of ${contentIndex?.total_supported ?? 0} supported files indexed.`}</p></div>{contentIndex?.scope_upgrade_required ? <button className="primary" onClick={() => connectGoogle(true)}>Reconnect once</button> : <button className="primary" disabled={indexBusy} onClick={buildContentIndex}>{indexBusy ? 'Indexing…' : 'Index next 10'}</button>}</article>
            <section className="analytics-grid">
              <AnalyticsList title="Subjects" items={smartAnalytics?.subjects || []} />
              <AnalyticsList title="Topics" items={smartAnalytics?.topics || []} />
              <AnalyticsList title="Categories" items={smartAnalytics?.categories || []} />
              <AnalyticsList title="Languages" items={smartAnalytics?.languages || []} />
              <AnalyticsList title="Created by month" items={smartAnalytics?.months || []} />
            </section>
          </section>
        )}

        {activeView === 'ledger' && (
          <section className="page-section"><div className="page-title"><div><p className="eyebrow">FROM TRACKING START FORWARD</p><h2>Removal footprint</h2></div><Trash2 size={25} /></div><article className="card"><div className="card-head"><div><h2>{google?.tracking_started_at ? 'Tracking active' : 'Start future tracking'}</h2><p className="muted">Google may report “removed” when a file is deleted or when access is lost. We preserve the last-known metadata and never falsely claim permanent deletion.</p></div><button className="primary" onClick={syncChanges}><RefreshCw size={15} />{google?.tracking_started_at ? 'Sync now' : 'Create baseline'}</button></div>{google?.tracking_started_at && <div className="tracking-meta">Started: {formatDate(google.tracking_started_at)} · Last sync: {formatDate(google.last_synced_at)}</div>}<LedgerTable items={ledger} /></article></section>
        )}

        {activeView === 'users' && (
          <section className="page-section"><div className="page-title"><div><p className="eyebrow">DELEGATED ACCESS</p><h2>Organisation users</h2></div><Users size={25} /></div>{canManage ? <section className="grid-two admin-grid"><article className="card"><div className="card-head"><div><p className="eyebrow">CREATE ACCOUNT</p><h2>New user</h2></div><Plus /></div><form className="form-grid" onSubmit={createUser}><label>Full name<input value={newUser.full_name} onChange={event => setNewUser({ ...newUser, full_name: event.target.value })} required /></label><label>Email<input type="email" value={newUser.email} onChange={event => setNewUser({ ...newUser, email: event.target.value })} required /></label><label>Temporary password<input type="password" minLength={10} value={newUser.password} onChange={event => setNewUser({ ...newUser, password: event.target.value })} required /></label><label>Role<select value={newUser.role} onChange={event => setNewUser({ ...newUser, role: event.target.value })}><option value="user">User</option><option value="viewer">Viewer</option><option value="auditor">Auditor</option><option value="manager">Manager</option><option value="org_admin">Organisation admin</option></select></label><button className="primary">Create user</button></form></article><article className="card"><div className="card-head"><div><p className="eyebrow">ACCESS DIRECTORY</p><h2>{users.length} users</h2></div><Users /></div><div className="table-wrap"><table><thead><tr><th>User</th><th>Role</th><th>Status</th></tr></thead><tbody>{users.map(item => <tr key={item.id}><td><strong>{item.full_name}</strong><small>{item.email}</small></td><td>{item.role.replace('_', ' ')}</td><td><span className={`badge ${item.is_active ? 'active' : ''}`}>{item.is_active ? 'Active' : 'Disabled'}</span></td></tr>)}</tbody></table></div></article></section> : <article className="card empty-state"><ShieldCheck size={38} /><h2>Administrator permission required</h2></article>}</section>
        )}

        {activeView === 'settings' && canManage && (
          <section className="page-section"><div className="page-title"><div><p className="eyebrow">WHITE-LABEL CONTROL</p><h2>Branding and product identity</h2></div><ImageIcon size={25} /></div><form className="card branding-form" onSubmit={saveBranding}><div className="logo-preview">{branding.logo_data_url ? <img src={branding.logo_data_url} alt="Logo preview" /> : <Sparkles />}</div><div className="settings-grid"><label>Product name<input value={branding.app_name} onChange={event => setBranding({ ...branding, app_name: event.target.value })} /></label><label>Tagline<input value={branding.tagline} onChange={event => setBranding({ ...branding, tagline: event.target.value })} /></label><label>Product creator<input value={branding.product_creator} onChange={event => setBranding({ ...branding, product_creator: event.target.value })} /></label><label>Accent colour<input type="color" value={branding.accent_color} onChange={event => setBranding({ ...branding, accent_color: event.target.value })} /></label><label className="file-label">Logo (PNG/JPEG/WebP, max 500 KB)<input type="file" accept="image/png,image/jpeg,image/webp" onChange={event => handleLogo(event.target.files?.[0])} /></label></div><div className="actions"><button className="primary">Save branding</button><button type="button" className="secondary" onClick={() => setBranding({ ...branding, logo_data_url: undefined })}>Remove logo</button><button type="button" className="secondary" onClick={() => connectGoogle(true)}>Reconnect Google / change permissions</button></div></form></section>
        )}
      </main>
    </div>
  )
}

function AnalyticsList({ title, items }: { title: string; items: AnalyticsBucket[] }) {
  return <article className="card analytics-list"><h3>{title}</h3>{items.length ? items.slice(0, 12).map(item => <div className="analytics-row" key={item.label}><span>{item.label}</span><strong>{item.count}</strong></div>) : <p className="muted">No classified data yet.</p>}</article>
}

function Metric({ icon, label, value }: { icon: JSX.Element; label: string; value?: number }) {
  return <article className="metric tilt-card">{icon}<div><span>{label}</span><strong>{value ?? '—'}</strong></div></article>
}

function EmptyConnect({ connect }: { connect: () => void }) {
  return <article className="card empty-state"><FolderSearch size={38} /><h2>Connect Google Drive first</h2><p className="muted">The first consent is stored securely and reused automatically.</p><button className="primary" onClick={connect}>Connect Google Drive</button></article>
}

function DriveResultsTable({ files }: { files: DriveFile[] }) {
  return <div className="table-wrap"><table className="drive-table"><thead><tr><th>Name & intelligence</th><th>Type</th><th>Created / uploaded</th><th>Modified</th><th>Owner</th><th>Access</th><th>Size</th></tr></thead><tbody>{files.map(file => <tr key={file.id}><td><div className="file-title">{file.webViewLink ? <a href={file.webViewLink} target="_blank" rel="noreferrer">{file.name}</a> : file.name}{file.trashed && <span className="danger-chip">In Trash</span>}</div><div className="semantic-chips">{[file.aiMetadata?.category, file.aiMetadata?.subject, file.aiMetadata?.topic, file.aiMetadata?.subtopic, file.aiMetadata?.grade, file.aiMetadata?.language].filter(Boolean).slice(0, 5).map(value => <em key={String(value)}>{value}</em>)}</div></td><td>{friendlyType(file.mimeType)}</td><td>{formatDate(file.createdTime)}</td><td>{formatDate(file.modifiedTime)}<small>{file.lastModifyingUser?.displayName || file.lastModifyingUser?.emailAddress || ''}</small></td><td>{file.owners?.[0]?.displayName || file.owners?.[0]?.emailAddress || '—'}<small>{file.ownedByMe ? 'Owned by me' : ''}</small></td><td><span className={`access-chip ${file.shared ? 'shared' : 'private'}`}>{file.shared ? 'Shared' : 'Private'}</span><small>{file.sharingUser?.displayName || file.sharingUser?.emailAddress || (file.sharedWithMeTime ? 'Shared with me' : '')}</small></td><td>{formatBytes(file.size)}</td></tr>)}</tbody></table></div>
}

function LedgerTable({ items }: { items: DriveLedger[] }) {
  if (items.length === 0) return <div className="empty-state compact"><p>No ledger entries yet. Create a baseline, then sync changes.</p></div>
  return <div className="table-wrap"><table className="drive-table"><thead><tr><th>Last known item</th><th>Status</th><th>Owner snapshot</th><th>Created</th><th>Last seen / removed</th><th>Restore</th></tr></thead><tbody>{items.map(item => <tr key={item.id}><td>{item.name || item.file_id}<small>{item.mime_type || item.file_id}</small></td><td><span className={`badge ${item.status === 'active' ? 'active' : ''}`}>{item.status.replaceAll('_', ' ')}</span></td><td>{item.owner_snapshot?.[0]?.displayName || item.owner_snapshot?.[0]?.emailAddress || '—'}</td><td>{formatDate(item.created_time)}</td><td>{formatDate(item.removed_detected_at || item.last_seen_at)}</td><td>{item.restore_possible === true ? 'Possible after write-scope approval' : item.restore_possible === false ? 'No' : 'Unknown'}</td></tr>)}</tbody></table></div>
}

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('ai-drive-token')))

  useEffect(() => {
    if (!localStorage.getItem('ai-drive-token')) return
    api<User>('/auth/me').then(setUser).catch(() => localStorage.removeItem('ai-drive-token')).finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading">Loading secure workspace…</div>
  if (!user) return <Login onLogin={setUser} />
  return <Dashboard user={user} onLogout={() => { localStorage.removeItem('ai-drive-token'); setUser(null) }} />
}
