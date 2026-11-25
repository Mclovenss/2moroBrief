"""One preparation/visibility path for pretest and production capture."""
import time

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36')


class CaptureFailure(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def failure_details(exc):
    code = getattr(exc, 'code', None)
    text = str(exc)
    if not code:
        lower = text.lower()
        code = ('timeout' if 'timeout' in lower or 'timed out' in lower else
                'overlay' if 'overlay' in lower or 'covered' in lower else
                'unstable' if 'stabiliz' in lower else
                'clipped' if 'viewport' in lower else
                'navigation' if 'net::' in lower or 'navigation' in lower else 'invalid')
    actions = {
        'ambiguous': 'Add a selector that uniquely identifies the proving passage.',
        'missing_text': 'Check the exact source wording or choose another verified passage.',
        'clipped': 'Choose a fully visible passage or chart; do not accept a truncated sentence.',
        'overlay': 'Dismiss the real overlay or choose an unobscured verified source.',
        'blocked': 'Choose another verified primary source; do not bypass the access challenge.',
        'http': 'Check the source URL and status or choose another verified source.',
        'timeout': 'Resume this run once; the same target has at most two attempts.',
        'navigation': 'Check connectivity and resume once within the existing attempt budget.',
        'unstable': 'Choose a stable target or resume once within the existing attempt budget.',
        'duplicate': 'Choose distinct evidence; changing the crop does not make a new screenshot.',
        'quota': 'Revise the source plan; attempt budgets remain in force across resumes.',
    }
    return {'failure_code': code, 'reason': text.splitlines()[0][:400],
            'retryable': code in {'timeout', 'navigation', 'unstable'},
            'next_action': actions.get(code, 'Inspect the capture inputs and fix the reported error.')}


# Check each non-space character of the exact passage, not just the surviving
# rectangles. This catches overflow, line-clamp, ellipses and partial overlays.
TEXT_VISIBILITY_JS = r"""(el, needle) => {
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const nodes=[]; let full='';
  for(let n;(n=walker.nextNode());){nodes.push({n,start:full.length});full+=n.data;}
  let norm=''; const map=[]; let space=true;
  for(let i=0;i<full.length;i++){
    const c=full[i]; if(c.trim()===''){if(!space){norm+=' ';map.push(i);}space=true;}
    else{norm+=c.toLowerCase();map.push(i);space=false;}
  }
  const want=needle.toLowerCase().trim().replace(/\s+/gu,' ');
  const at=norm.indexOf(want);
  if(!want || at<0)return {complete:false,code:'missing_text',reason:'Exact proving text was not found.'};
  if(norm.indexOf(want,at+1)>=0)return {complete:false,code:'ambiguous',reason:'Proving text occurs more than once inside the selected element.'};
  const locate=off=>{for(let i=nodes.length-1;i>=0;i--)if(nodes[i].start<=off)return [nodes[i].n,off-nodes[i].start];};
  let checked=0;
  for(let i=at;i<at+want.length;i++){
    if(norm[i]===' ')continue;
    const [node,off]=locate(map[i]); const parent=node.parentElement;
    let left=0,top=0,right=innerWidth,bottom=innerHeight;
    for(let a=parent;a && a!==document.documentElement && a!==document.body;a=a.parentElement){
      const s=getComputedStyle(a),b=a.getBoundingClientRect();
      if(s.display==='none'||s.visibility!=='visible'||Number(s.opacity)===0)
        return {complete:false,code:'clipped',reason:'Part of the proving text is hidden.'};
      if(s.clipPath!=='none')return {complete:false,code:'clipped',reason:'A clip-path prevents complete text visibility verification.'};
      if(s.textOverflow==='ellipsis' && a.scrollWidth>a.clientWidth+1)
        return {complete:false,code:'clipped',reason:'The proving text is inside an ellipsis-truncated element.'};
      if(/hidden|clip|scroll|auto/.test(s.overflowX)){left=Math.max(left,b.left+a.clientLeft);right=Math.min(right,b.left+a.clientLeft+a.clientWidth);}
      if(/hidden|clip|scroll|auto/.test(s.overflowY)){top=Math.max(top,b.top+a.clientTop);bottom=Math.min(bottom,b.top+a.clientTop+a.clientHeight);}
    }
    const r=document.createRange();r.setStart(node,off);r.setEnd(node,off+1);
    const boxes=Array.from(r.getClientRects()).filter(b=>b.width>0 && b.height>0);
    if(!boxes.length)return {complete:false,code:'clipped',reason:'A proving-text character has no visible rectangle.'};
    for(const b of boxes){
      if(b.left<left-1||b.top<top-1||b.right>right+1||b.bottom>bottom+1)
        return {complete:false,code:'clipped',reason:'The complete proving sentence does not fit its visible clipping bounds.'};
      const hit=document.elementFromPoint((b.left+b.right)/2,(b.top+b.bottom)/2);
      // A descendant of this text node's parent can be an opaque positioned
      // cover. Only the actual text parent or its ancestors can own this glyph.
      if(!hit || !(parent===hit || hit.contains(parent)))
        return {complete:false,code:'overlay',reason:'An overlay obscures part of the proving sentence.'};
    }
    checked++;
  }
  return {complete:true,checked_characters:checked,matched_text:needle};
}"""


def locate_target(page, cap):
    if cap.get('selector'):
        candidates, strategy = page.locator(cap['selector']), 'selector'
    elif cap.get('role'):
        candidates, strategy = page.get_by_role(cap['role'], name=cap.get('target_text') or ''), 'get_by_role'
    elif cap.get('target_text'):
        candidates, strategy = page.get_by_text(cap['target_text'], exact=bool(cap.get('exact'))), 'get_by_text'
    else:
        candidates, strategy = page.locator('h1'), 'measured_h1'
    if candidates.count() == 0:
        try:
            candidates.first.wait_for(state='attached', timeout=8000)
        except Exception:
            pass
    count = candidates.count()
    if count > 30:
        raise CaptureFailure('ambiguous', 'Too many locator matches; supply a unique selector.')
    visible = [candidates.nth(i) for i in range(count) if candidates.nth(i).is_visible()]
    if not visible:
        raise CaptureFailure('missing_text', f'{strategy} locator matched no visible target on the page')
    if len(visible) != 1:
        raise CaptureFailure('ambiguous', f'{strategy} locator matched {len(visible)} visible targets; select the proving passage explicitly')
    return visible[0], strategy


def measure_target(page, locator, cap):
    from tools.swarm_screenshot_harvester import stable_target_bbox, measure_text_highlights
    bbox = stable_target_bbox(page, locator)
    lines, coverage = None, None
    if cap.get('target_text'):
        coverage = locator.evaluate(TEXT_VISIBILITY_JS, cap['target_text'])
        if not isinstance(coverage, dict) or not coverage.get('complete'):
            coverage = coverage if isinstance(coverage, dict) else {}
            raise CaptureFailure(coverage.get('code', 'missing_text'), coverage.get('reason', 'Cannot verify complete proving text visibility.'))
        lines = measure_text_highlights(page, locator, ' '.join(cap['target_text'].split()), clip=bbox)
        if not lines:
            raise CaptureFailure('missing_text', 'Exact proving text has no measured highlight lines; paragraph-outline fallback is not allowed for text evidence.')
    return {'bbox': bbox, 'highlights': lines, 'text_coverage': coverage}


def prepare_target(page, cap):
    from tools.swarm_screenshot_harvester import prepare_page_for_broadcast
    started = time.monotonic()
    response = page.goto(cap['url'], wait_until='domcontentloaded', timeout=25000)
    if response is None:
        raise CaptureFailure('navigation', 'Navigation returned no source response.')
    if response.status >= 400:
        raise CaptureFailure('http', f'Source returned HTTP {response.status}')
    prepare_page_for_broadcast(page)
    if any(m in page.title().lower() for m in ('just a moment', 'access denied', 'verify you are human', 'security challenge')):
        raise CaptureFailure('blocked', 'Source is blocked by an access or browser challenge')
    locator, strategy = locate_target(page, cap)
    from tools.swarm_screenshot_harvester import _page_dpr
    dpr = _page_dpr(page)
    for _ in range(3):
        box = locator.bounding_box(timeout=4000)
        if not box or box['height'] * dpr >= 30:
            break
        locator = locator.locator('xpath=..')
    measured = measure_target(page, locator, cap)
    return {**measured, 'locator': locator, 'match_strategy': strategy,
            'final_url': page.url, 'elapsed_seconds': round(time.monotonic() - started, 3)}
