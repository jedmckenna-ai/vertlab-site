import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';
const allowed = new Set(['https://vertlab.app', 'https://www.vertlab.app', 'https://vertlab.pages.dev']);
Deno.serve(async (req) => {
 const origin = req.headers.get('origin') || '';
 const headers = {'Access-Control-Allow-Origin': allowed.has(origin) ? origin : 'https://vertlab.app', 'Access-Control-Allow-Headers':'content-type', 'Access-Control-Allow-Methods':'POST, OPTIONS', 'Vary':'Origin', 'Content-Type':'application/json', 'Cache-Control':'no-store'};
 const reply = (status:number, data:unknown) => new Response(JSON.stringify(data), {status,headers});
 if (!allowed.has(origin)) return reply(403,{error:'Origin not allowed'});
 if (req.method === 'OPTIONS') return new Response(null,{status:204,headers});
 if (req.method !== 'POST') return reply(405,{error:'Method not allowed'});
 if (Number(req.headers.get('content-length') || 0)>2048) return reply(413,{error:'Request too large'});
 try {
  const raw=await req.text();if(raw.length>2048)return reply(413,{error:'Request too large'});
  const body=JSON.parse(raw);
  if(body.website)return reply(200,{ok:true});
  const email=typeof body.email==='string'?body.email.trim().toLowerCase():'';
  if(email.length>254 || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email))return reply(400,{error:'Please enter a valid email address.'});
  const db=createClient(Deno.env.get('SUPABASE_URL')!,Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const {error}=await db.from('website_waitlist').upsert({email,source:body.source==='footer'?'footer':'hero',consent_version:'launch-email-v1'},{onConflict:'email',ignoreDuplicates:true});
  if(error){console.error('Waitlist storage unavailable',error.code);return reply(503,{error:'Could not save your email. Please try again.'});}
  return reply(200,{ok:true});
 }catch{return reply(400,{error:'Invalid request'});}
});
