/** Resolve only within the warehouse list already authorized by the server. */
export function centralWarehouseId(warehouses: readonly { id: string }[]): string {
  return warehouses.length === 1 ? warehouses[0]!.id : ''
}

export function warehouseConfigurationError(warehouses: readonly { id: string }[]): string {
  if (!warehouses.length) return 'Chưa có kho tổng khả dụng. Vui lòng kiểm tra cấu hình hệ thống.'
  if (warehouses.length !== 1) return 'Cấu hình có nhiều kho khả dụng. Cần xác định kho tổng trước khi tiếp tục.'
  return ''
}
