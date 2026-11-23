import { Router } from 'express'
import { authenticate } from '../middleware/auth.js'
import { requirePermission } from '../middleware/permission.js'
import { asyncHandler } from '../utils/http-error.js'
import { ok } from '../utils/response.js'
import { buildPermissionTree } from '../utils/serializers.js'
import { getAllPermissionRows } from '../services/permission-service.js'

const router = Router()
router.use(authenticate)

router.get(
  '/',
  requirePermission('system:role:list'),
  asyncHandler(async (req, res) => {
    const rows = await getAllPermissionRows()
    ok(res, buildPermissionTree(rows))
  }),
)

export default router
