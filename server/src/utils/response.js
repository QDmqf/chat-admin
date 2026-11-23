export function ok(res, data = null, message = 'success') {
  return res.status(200).json({ code: 200, message, data })
}

export function fail(res, status, message) {
  return res.status(status).json({ code: status, message, data: null })
}
