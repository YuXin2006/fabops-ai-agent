import { useState, useEffect, useRef } from 'react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import './App.css'

const MARKDOWN_PLUGINS = [remarkGfm]

type Equipment = {
  id: number
  name: string
  type: string
  status: string
  location: string
}

type Alarm = {
  id: number
  equipment_id: number
  alarm_code: string
  message: string
  timestamp: string
  severity: string
}

type WorkOrder = {
  id: number
  work_order_no: string
  equipment_id: number
  alarm_code: string
  maintenance_type: string
  description: string
  priority: string
  status: string
  created_at: string
}

type DiagnosisResponse = {
  status?: string
  question_type?: string | null
  thread_id: string | null
  requires_human_approval?: boolean
  diagnosis?: {
    content?: string
  }
}

const STATUS_OUT_OF_SCOPE = 'out_of_scope'
const STATUS_ACTION_DECLINED = 'action_request_declined'

type ApprovalResponse = {
  human_approved: boolean | null
  work_order_no?: string | null
}

const REQUEST_TIMEOUT_MS = 15000
const APPROVAL_TIMEOUT_MS = 60000
const DIAGNOSIS_TIMEOUT_MS = 180000

const API_BASE = ''

async function readErrorDetail(
  response: Response,
  fallback: string,
): Promise<string> {
  try {
    const body = await response.json()
    const detail = body?.detail

    if (typeof detail === 'string') {
      return detail
    }

    if (detail && typeof detail === 'object') {
      if (typeof detail.message === 'string') {
        return typeof detail.trace_path === 'string'
          ? `${detail.message} (trace: ${detail.trace_path})`
          : detail.message
      }
    }
  } catch {
    // Body was not JSON; fall back to a status-based message.
  }

  return `${fallback} (HTTP ${response.status})`
}

async function fetchJson<T>(
  url: string,
  options: RequestInit = {},
  timeoutMs: number = REQUEST_TIMEOUT_MS,
): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
    })

    if (!response.ok) {
      throw new Error(await readErrorDetail(response, 'Request failed'))
    }

    return (await response.json()) as T
  } catch (err) {
    if (err instanceof Error && err.name === 'AbortError') {
      throw new Error(
        `Request timed out after ${Math.round(timeoutMs / 1000)}s`,
      )
    }

    throw err
  } finally {
    clearTimeout(timer)
  }
}

function App() {
  const [equipment, setEquipment] = useState<Equipment[]>([])
  const [alarms, setAlarms] = useState<Alarm[]>([])
  const [selectedEquipment, setSelectedEquipment] =
    useState<Equipment | null>(null)
  const [loading, setLoading] = useState(true)
  const [alarmLoading, setAlarmLoading] = useState(false)
  const [error, setError] = useState('')
  const [alarmError, setAlarmError] = useState('')
  const [diagnosis, setDiagnosis] = useState('')
  const [diagnosisStatus, setDiagnosisStatus] = useState('')
  const [question, setQuestion] = useState('')
  const [askQuestion, setAskQuestion] = useState('')
  const [selectedAlarmCode, setSelectedAlarmCode] = useState('')
  const [diagnosisLoading, setDiagnosisLoading] = useState(false)
  const [diagnosisError, setDiagnosisError] = useState('')
  const [threadId, setThreadId] = useState('')
  const [requiresHumanApproval, setRequiresHumanApproval] = useState(true)
  const [approvalLoading, setApprovalLoading] = useState(false)
  const [approvalResult, setApprovalResult] = useState('')
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([])
  const [workOrderError, setWorkOrderError] = useState('')
  const [workOrderNotice, setWorkOrderNotice] = useState('')
  const [selectedWorkOrderIds, setSelectedWorkOrderIds] = useState<number[]>(
    [],
  )
  const [workOrderDeleting, setWorkOrderDeleting] = useState(false)
  const selectAllRef = useRef<HTMLInputElement | null>(null)
  useEffect(() => {
    fetchJson<Equipment[]>(`${API_BASE}/equipment`)
      .then((data) => {
        setEquipment(data)
      })
      .catch((err: Error) => {
        setError(err.message)
      })
      .finally(() => {
        setLoading(false)
      })
  }, [])
  useEffect(() => {
    fetchJson<WorkOrder[]>(`${API_BASE}/maintenance/work-orders`)
      .then((data) => {
        setWorkOrders(data)
      })
      .catch((err: Error) => {
        setWorkOrderError(err.message)
      })
  }, [])
  const resetDiagnosisState = () => {
    setDiagnosis('')
    setDiagnosisStatus('')
    setDiagnosisError('')
    setThreadId('')
    setRequiresHumanApproval(true)
    setApprovalResult('')
  }

  const handleEquipmentClick = (item: Equipment) => {
    resetDiagnosisState()
    setSelectedEquipment(item)
    setAlarms([])
    setAlarmError('')
    setAlarmLoading(true)
    setSelectedAlarmCode('')

    fetchJson<Alarm[]>(`${API_BASE}/alarms/${item.id}`)
      .then((data) => {
        setAlarms(data)
        setSelectedAlarmCode(data[0]?.alarm_code ?? '')
      })
      .catch((err: Error) => {
        setAlarmError(err.message)
      })
      .finally(() => {
        setAlarmLoading(false)
      })
  }

  const handleBack = () => {
    resetDiagnosisState()
    setSelectedEquipment(null)
    setAlarms([])
    setAlarmError('')
    setSelectedAlarmCode('')
  }
  const handleDiagnosis = () => {
    if (!selectedEquipment || !selectedAlarmCode) {
      return
    }

    setDiagnosis('')
    setDiagnosisStatus('')
    setDiagnosisError('')
    setDiagnosisLoading(true)

    fetchJson<DiagnosisResponse>(
      `${API_BASE}/agent/diagnose`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          equipment_name: selectedEquipment.name,
          alarm_code: selectedAlarmCode,
          ...(question.trim() ? { question: question.trim() } : {}),
        }),
      },
      DIAGNOSIS_TIMEOUT_MS,
    )
      .then((data) => {
        setDiagnosis(data.diagnosis?.content ?? '')
        setDiagnosisStatus(data.status ?? '')
        setThreadId(data.thread_id ?? '')
        setRequiresHumanApproval(
          data.requires_human_approval ?? true,
        )
        setApprovalResult('')
      })
      .catch((err: Error) => {
        setDiagnosisError(err.message)
      })
      .finally(() => {
        setDiagnosisLoading(false)
      })
  }

  const handleAsk = () => {
    const trimmedQuestion = askQuestion.trim()

    if (!trimmedQuestion) {
      return
    }

    setDiagnosis('')
    setDiagnosisStatus('')
    setDiagnosisError('')
    setThreadId('')
    setApprovalResult('')
    setDiagnosisLoading(true)

    fetchJson<DiagnosisResponse>(
      `${API_BASE}/agent/ask`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question: trimmedQuestion,
        }),
      },
      DIAGNOSIS_TIMEOUT_MS,
    )
      .then((data) => {
        setDiagnosis(data.diagnosis?.content ?? '')
        setDiagnosisStatus(data.status ?? '')
        setThreadId(data.thread_id ?? '')
        setRequiresHumanApproval(
          data.requires_human_approval ?? true,
        )
        setApprovalResult('')
      })
      .catch((err: Error) => {
        setDiagnosisError(err.message)
      })
      .finally(() => {
        setDiagnosisLoading(false)
      })
  }

  const handleApproval = (approved: boolean) => {
    if (!threadId) {
      return
    }

    setApprovalLoading(true)
    setDiagnosisError('')

    fetchJson<ApprovalResponse>(
      `${API_BASE}/agent/approve`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          thread_id: threadId,
          approved,
        }),
      },
      APPROVAL_TIMEOUT_MS,
    )
      .then((data) => {
        if (data.human_approved) {
          setApprovalResult(
            data.work_order_no
              ? `Agent recommendation approved. Work order ${data.work_order_no} created.`
              : 'Agent recommendation approved.',
          )
        } else {
          setApprovalResult('Agent recommendation rejected.')
        }

        fetchJson<WorkOrder[]>(
          `${API_BASE}/maintenance/work-orders`,
        )
          .then((orders) => {
            setWorkOrders(orders)
          })
          .catch((err: Error) => {
            setWorkOrderError(err.message)
          })
      })
      .catch((err: Error) => {
        setDiagnosisError(err.message)
      })
      .finally(() => {
        setApprovalLoading(false)
      })
  }

  const toggleWorkOrderSelection = (id: number) => {
    setSelectedWorkOrderIds((prev) =>
      prev.includes(id)
        ? prev.filter((item) => item !== id)
        : [...prev, id],
    )
  }

  const toggleAllWorkOrders = () => {
    setSelectedWorkOrderIds((prev) =>
      prev.length === workOrders.length
        ? []
        : workOrders.map((item) => item.id),
    )
  }

  const handleDeleteSelectedWorkOrders = () => {
    if (
      selectedWorkOrderIds.length === 0 ||
      workOrderDeleting
    ) {
      return
    }

    const confirmed = window.confirm(
      `Delete ${selectedWorkOrderIds.length} work order(s)? This cannot be undone.`,
    )

    if (!confirmed) {
      return
    }

    setWorkOrderDeleting(true)
    setWorkOrderNotice('')
    setWorkOrderError('')

    fetchJson<{
      deleted_ids: number[]
      missing_ids: number[]
    }>(
      `${API_BASE}/maintenance/work-orders/bulk-delete`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ids: selectedWorkOrderIds,
        }),
      },
    )
      .then((data) => {
        const deletedIds = new Set(data.deleted_ids)

        setWorkOrders((prev) =>
          prev.filter((item) => !deletedIds.has(item.id)),
        )

        setSelectedWorkOrderIds([])

        const missingCount = data.missing_ids.length

        setWorkOrderNotice(
          missingCount > 0
            ? `Deleted ${data.deleted_ids.length} work order(s). ${missingCount} already removed.`
            : `Deleted ${data.deleted_ids.length} work order(s).`,
        )
      })
      .catch((err: Error) => {
        setWorkOrderError(err.message)
      })
      .finally(() => {
        setWorkOrderDeleting(false)
      })
  }

  useEffect(() => {
    const node = selectAllRef.current

    if (node) {
      node.indeterminate =
        selectedWorkOrderIds.length > 0 &&
        selectedWorkOrderIds.length < workOrders.length
    }
  }, [selectedWorkOrderIds, workOrders])

  const alarmCodeOptions = Array.from(
    new Map(alarms.map((alarm) => [alarm.alarm_code, alarm])).values(),
  )

  const diagnosisResultBlock = (
    <>
      {diagnosisStatus === STATUS_OUT_OF_SCOPE && (
        <div className="result-notice notice-refused">
          <strong>Request not processed</strong>
          <span>
            This question is outside the scope of the FabOps
            agent. No equipment data was collected and no
            diagnosis was produced.
          </span>
        </div>
      )}
      {diagnosisStatus === STATUS_ACTION_DECLINED && (
        <div className="result-notice notice-declined">
          <strong>No action executed</strong>
          <span>
            The agent does not execute operations. No
            equipment state was changed and no work order
            was created.
          </span>
        </div>
      )}
      {diagnosis && (
        <div
          className={
            diagnosisStatus === STATUS_OUT_OF_SCOPE ||
            diagnosisStatus === STATUS_ACTION_DECLINED
              ? 'diagnosis-result result-muted'
              : 'diagnosis-result'
          }
        >
          <div className="diagnosis-markdown">
            <Markdown remarkPlugins={MARKDOWN_PLUGINS}>
              {diagnosis}
            </Markdown>
          </div>
        </div>
      )}
      {diagnosis && threadId && requiresHumanApproval && !approvalResult && (
        <div className="approval-panel">
          <p className="approval-warning">
            Human approval is required before accepting
            the Agent recommendation.
          </p>

          <div className="approval-actions">
            <button
              type="button"
              className="approve-button"
              onClick={() => handleApproval(true)}
              disabled={approvalLoading}
            >
              {approvalLoading ? 'Submitting...' : 'Approve'}
            </button>

            <button
              type="button"
              className="reject-button"
              onClick={() => handleApproval(false)}
              disabled={approvalLoading}
            >
              Reject
            </button>
          </div>
        </div>
      )}
      {approvalResult && (
        <div className="approval-result">
          {approvalResult}
        </div>
      )}
    </>
  )

  return (
    <main className="dashboard">
      {!selectedEquipment ? (
        <>
          <header className="dashboard-header">
            <div>
              <p className="eyebrow">FABOPS AI AGENT</p>
              <h1>Equipment Dashboard</h1>
              <p className="subtitle">
                Monitor equipment status across the fab.
              </p>
            </div>

            <div className="equipment-count">
              <span>Total Equipment</span>
              <strong>{equipment.length}</strong>
            </div>
          </header>

          {loading && (
            <div className="message">
              Loading equipment data...
            </div>
          )}

          {error && (
            <div className="message error">
              Failed to load equipment data: {error}
            </div>
          )}

          {!loading && !error && (
            <section className="equipment-grid">
              {equipment.map((item) => (
                <article
                  className="equipment-card"
                  key={item.id}
                  onClick={() => handleEquipmentClick(item)}
                >
                  <div className="equipment-card-header">
                    <div>
                      <p className="equipment-type">{item.type}</p>
                      <h2>{item.name}</h2>
                    </div>

                    <span
                      className={`status status-${item.status.toLowerCase()}`}
                    >
                      {item.status}
                    </span>
                  </div>

                  <div className="equipment-info">
                    <div>
                      <span>Location</span>
                      <strong>{item.location}</strong>
                    </div>

                    <div>
                      <span>Equipment ID</span>
                      <strong>{item.id}</strong>
                    </div>
                  </div>

                  <div className="equipment-action">
                    View alarms →
                  </div>
                </article>
              ))}
            </section>
          )}

          <div className="diagnosis-panel">
            <div>
              <p className="eyebrow">FABOPS AI AGENT</p>
              <h2>Ask the Agent</h2>
              <p className="diagnosis-subtitle">
                Ask an equipment or maintenance question without
                selecting a specific equipment first.
              </p>
            </div>
            <label className="question-field">
              <span>Your question</span>
              <textarea
                className="question-input"
                value={askQuestion}
                onChange={(event) => setAskQuestion(event.target.value)}
                rows={3}
                placeholder="e.g. What is the recommended first response when chamber pressure alarm E2034 occurs?"
              />
            </label>
            <button
              type="button"
              className="diagnosis-button"
              onClick={handleAsk}
              disabled={diagnosisLoading || !askQuestion.trim()}
            >
              {diagnosisLoading ? 'Analyzing...' : 'Ask FabOps Agent'}
            </button>
            {diagnosisError && (
              <div className="message error">
                Failed to run request: {diagnosisError}
              </div>
            )}
            {diagnosisResultBlock}
          </div>

          {workOrderError && (
            <div className="message error">
              Failed to load work orders: {workOrderError}
            </div>
          )}

          <section className="work-order-panel">
            <div className="work-order-header">
              <div>
                <p className="eyebrow">MAINTENANCE</p>
                <h2>Maintenance Work Orders</h2>
                <p className="subtitle">
                  Track maintenance actions created from Agent recommendations.
                </p>
              </div>

              <div className="equipment-count">
                <span>Open Work Orders</span>
                <strong>
                  {workOrders.filter(
                    (item) => item.status === 'OPEN',
                  ).length}
                </strong>
              </div>
            </div>

            {workOrderNotice && (
              <div className="work-order-notice">
                {workOrderNotice}
              </div>
            )}

            {workOrders.length === 0 ? (
              <div className="message">
                No maintenance work orders.
              </div>
            ) : (
              <>
                <div className="work-order-toolbar">
                  <label className="work-order-select-all">
                    <input
                      ref={selectAllRef}
                      type="checkbox"
                      checked={
                        selectedWorkOrderIds.length > 0 &&
                        selectedWorkOrderIds.length ===
                          workOrders.length
                      }
                      onChange={toggleAllWorkOrders}
                    />
                    <span>Select all ({workOrders.length})</span>
                  </label>

                  <div className="work-order-toolbar-actions">
                    <span className="work-order-selected-count">
                      {selectedWorkOrderIds.length} selected
                    </span>

                    <button
                      type="button"
                      className="work-order-delete-button"
                      disabled={
                        selectedWorkOrderIds.length === 0 ||
                        workOrderDeleting
                      }
                      onClick={handleDeleteSelectedWorkOrders}
                    >
                      {workOrderDeleting
                        ? 'Deleting...'
                        : 'Delete Selected'}
                    </button>
                  </div>
                </div>

                <div className="work-order-list">
                {workOrders.map((workOrder) => (
                  <article
                    className={`work-order-card${
                      selectedWorkOrderIds.includes(workOrder.id)
                        ? ' selected'
                        : ''
                    }`}
                    key={workOrder.id}
                  >
                    <div className="work-order-main">
                      <label className="work-order-checkbox">
                        <input
                          type="checkbox"
                          checked={selectedWorkOrderIds.includes(
                            workOrder.id,
                          )}
                          onChange={() =>
                            toggleWorkOrderSelection(
                              workOrder.id,
                            )
                          }
                        />
                      </label>

                      <div className="work-order-text">
                        <span className="work-order-number">
                          {workOrder.work_order_no}
                        </span>

                        <h3>{workOrder.maintenance_type}</h3>

                        <p>{workOrder.description}</p>
                      </div>

                      <span
                        className={`work-order-status status-${workOrder.status.toLowerCase()}`}
                      >
                        {workOrder.status}
                      </span>
                    </div>

                    <div className="work-order-info">
                      <div>
                        <span>Equipment ID</span>
                        <strong>{workOrder.equipment_id}</strong>
                      </div>

                      <div>
                        <span>Alarm</span>
                        <strong>{workOrder.alarm_code}</strong>
                      </div>

                      <div>
                        <span>Priority</span>
                        <strong>{workOrder.priority}</strong>
                      </div>

                      <div>
                        <span>Created</span>
                        <strong>
                          {new Date(
                            workOrder.created_at,
                          ).toLocaleString()}
                        </strong>
                      </div>
                    </div>
                  </article>
                  ))}
                </div>
              </>
            )}
          </section>
        </>
      ) : (
        <>
          <header className="dashboard-header">
            <div>
              <button
                type="button"
                className="back-button"
                onClick={handleBack}
              >
                ← Back to Equipment
              </button>

              <p className="eyebrow">FABOPS AI AGENT</p>
              <h1>{selectedEquipment.name} Alarms</h1>
              <p className="subtitle">
                Alarm history for {selectedEquipment.name}.
              </p>
            </div>

            <div className="equipment-count">
              <span>Total Alarms</span>
              <strong>{alarms.length}</strong>
            </div>
          </header>

          {alarmLoading && (
            <div className="message">
              Loading alarm data...
            </div>
          )}

          {alarmError && (
            <div className="message error">
              Failed to load alarm data: {alarmError}
            </div>
          )}

          {!alarmLoading && !alarmError && (
            <section className="alarm-list">
              {alarms.map((alarm) => (
                <article className="alarm-card" key={alarm.id}>
                  <div className="alarm-main">
                    <div>
                      <span
                        className={`severity severity-${alarm.severity.toLowerCase()}`}
                      >
                        {alarm.severity}
                      </span>

                      <h2>{alarm.alarm_code}</h2>
                      <p>{alarm.message}</p>
                    </div>

                    <time>
                      {new Date(alarm.timestamp).toLocaleString()}
                    </time>
                  </div>
                </article>
              ))}
            </section>


          )}
          <div className="diagnosis-panel">
            <div>
              <p className="eyebrow">FABOPS AI AGENT</p>
              <h2>AI Diagnosis</h2>
              <p className="diagnosis-subtitle">
                Analyze the current alarm with the FabOps Agent.
              </p>
            </div>
            <label className="question-field">
              <span>Alarm code</span>
              <select
                className="alarm-select"
                value={selectedAlarmCode}
                onChange={(event) => setSelectedAlarmCode(event.target.value)}
                disabled={alarmCodeOptions.length === 0}
              >
                {alarmCodeOptions.length === 0 && (
                  <option value="">No alarms available</option>
                )}
                {alarmCodeOptions.map((alarm) => (
                  <option key={alarm.alarm_code} value={alarm.alarm_code}>
                    {alarm.alarm_code} — {alarm.message}
                  </option>
                ))}
              </select>
            </label>
            <label className="question-field">
              <span>Your question (optional)</span>
              <textarea
                className="question-input"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                rows={3}
                placeholder="e.g. Is this the same root cause as last week, and should I check the pump or the sensor first?"
              />
            </label>
            <button
              type="button"
              className="diagnosis-button"
              onClick={handleDiagnosis}
              disabled={diagnosisLoading || !selectedAlarmCode}
            >
              {diagnosisLoading
                ? 'Analyzing...'
                : 'Analyze with FabOps Agent'}
            </button>
            {diagnosisError && (
              <div className="message error">
                Failed to run diagnosis: {diagnosisError}
              </div>
            )}
            {diagnosisResultBlock}
          </div>
        </>
      )}
    </main>
  )
}

export default App