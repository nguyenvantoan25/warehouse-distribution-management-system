import { command } from '../../shared/api/commands'

export const AVATAR_SIDE = 256
export const MAX_AVATAR_FILE = 3 * 1024 * 1024
export function validateAvatarFile(file: Pick<File,'size'|'type'>) {
  if (!['image/png','image/jpeg','image/webp'].includes(file.type)) throw new Error('Chọn ảnh PNG, JPG hoặc WebP.')
  if (file.size === 0 || file.size > MAX_AVATAR_FILE) throw new Error('Ảnh phải có dung lượng từ 1 byte đến 3 MB.')
}
export async function prepareAvatar(file: File): Promise<{ preview: string; pixels: string }> {
  validateAvatarFile(file)
  const bitmap = await createImageBitmap(file).catch(()=>{throw new Error('Không đọc được ảnh. Tệp có thể bị hỏng; hãy chọn ảnh khác.')})
  try {
    if (!bitmap.width || !bitmap.height || bitmap.width > 8192 || bitmap.height > 8192 || bitmap.width * bitmap.height > 20000000) throw new Error('Ảnh quá lớn. Hãy chọn ảnh dưới 20 megapixel, mỗi cạnh tối đa 8192 px.')
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = AVATAR_SIDE
    const context = canvas.getContext('2d')
    if (!context) throw new Error('Trình duyệt không hỗ trợ xử lý ảnh.')
    const size = Math.min(bitmap.width,bitmap.height)
    context.drawImage(bitmap,(bitmap.width-size)/2,(bitmap.height-size)/2,size,size,0,0,AVATAR_SIDE,AVATAR_SIDE)
    const data = context.getImageData(0,0,AVATAR_SIDE,AVATAR_SIDE).data
    let binary = ''
    for(let i=0;i<data.length;i+=8192) binary += String.fromCharCode(...data.subarray(i,i+8192))
    return {preview:canvas.toDataURL('image/png'),pixels:btoa(binary)}
  } finally { bitmap.close() }
}
export const saveAvatar = (pixels: string | null) => command<{ id:string; avatarUrl:string|null }>('/auth/avatar',{pixels})
