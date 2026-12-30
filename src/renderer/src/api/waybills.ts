import { http } from './http'
import type { components } from './types.gen'

export type WaybillQueryRequest = components['schemas']['WaybillQueryRequest']
export type WaybillQueryResponse = components['schemas']['WaybillQueryResponse']
export type WaybillCard = components['schemas']['WaybillCard']
export type DeliveryNoteCard = components['schemas']['DeliveryNoteCard']

export async function queryWaybills(
  request: Partial<WaybillQueryRequest> = {}
): Promise<WaybillQueryResponse> {
  const { data } = await http.post<WaybillQueryResponse>('/api/waybills/query', request)
  return data
}

export function isWaybillQueryResult(value: unknown): value is WaybillQueryResponse {
  if (!value || typeof value !== 'object') return false
  const status = (value as { status?: unknown }).status
  return status === 'ok' || status === 'need_login' || status === 'error'
}
