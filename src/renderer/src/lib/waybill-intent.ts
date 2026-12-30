const WAYBILL_QUERY_PATTERNS = [
  /查询.{0,40}运单/,
  /查看.{0,30}运单/,
  /查一?下.{0,30}运单/,
  /帮我查.{0,30}运单/,
  /运单查询/,
  /查运单/
]

/** 与后端 contains_waybill_keyword 保持一致，用于未登录时弹出登录框。 */
export function containsWaybillKeyword(text: string): boolean {
  const compact = text.replace(/\s+/g, '')
  if (!compact) return false
  return WAYBILL_QUERY_PATTERNS.some((pattern) => pattern.test(compact))
}
