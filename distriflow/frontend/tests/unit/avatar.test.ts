import { describe, expect, it } from 'vitest'
import { MAX_AVATAR_FILE, validateAvatarFile } from '../../src/features/accounts/avatar'
describe('avatar upload limits',()=>{
  it.each(['image/png','image/jpeg','image/webp'])('accepts %s within limit',type=>{
    expect(()=>validateAvatarFile({type,size:MAX_AVATAR_FILE})).not.toThrow()
  })
  it.each([{type:'image/svg+xml',size:100},{type:'text/html',size:100},{type:'image/png',size:0},{type:'image/png',size:MAX_AVATAR_FILE+1}])('rejects invalid upload %j',file=>{
    expect(()=>validateAvatarFile(file)).toThrow()
  })
})
