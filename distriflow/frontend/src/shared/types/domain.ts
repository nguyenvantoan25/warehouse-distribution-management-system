import type { DeliveryProgress } from './delivery'
export type HandoverStatus = 'ready_for_handover' | 'pending_confirmations' | 'handed_over' | 'destination_arrived' | 'delivered' | 'completed'
export interface Task { id: string; code: string; warehouseName: string; packages: string[]; status: HandoverStatus; shipperAccepted: boolean; arrivedAtWarehouse: boolean; scannedCodes: string[]; version: number; shipperId: string; shipperName: string; receiptId?: string | null; outboundId?: string | null; destinationName?: string | null; delivery?: DeliveryProgress | null }
