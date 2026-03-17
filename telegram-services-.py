import requests, hashlib, base64, json, time, random, string, threading
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from stem import Signal
from stem.control import Controller
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

host = "https://smmlox.com"
key = "key_1jhlt1fhm00b2s721es"

thost = '127.0.0.1'
tport = 9150
tctrl = 9151
tpass = ''

proxy = {
    'http': f'socks5h://{thost}:{tport}',
    'https': f'socks5h://{thost}:{tport}'
}

services = {
    '1': {'n': 'Telegram Reactions', 'i': '11043', 'c': '35892', 'q': '10'},
    '2': {'n': 'Twitter Views',      'i': '10872', 'c': '35892', 'q': '100'},
    '3': {'n': 'Telegram Views',     'i': '10871', 'c': '35892', 'q': '10'},
    '4': {'n': 'Instagram Views',    'i': '10870', 'c': '35892', 'q': '25'},
    '5': {'n': 'TikTok Views',       'i': '10869', 'c': '35892', 'q': '100'}
}

lock = threading.Lock()
count = 0
pool = []
pidx = 0
plock = threading.Lock()
mode = 'tor'


def nextproxy():
    global pidx
    with plock:
        p = pool[pidx % len(pool)]
        pidx += 1
        return {'http': p, 'https': p}


def getproxy():
    if mode == 'tor':
        return proxy
    return nextproxy()


def checkproxy(p):
    try:
        r = requests.get('http://checkip.amazonaws.com', proxies={'http': p, 'https': p}, timeout=8)
        if r.status_code == 200:
            return p
    except:
        pass
    return None


def loadproxies(path):
    global pool
    raw = []
    with open(path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if '://' not in line:
                line = 'http://' + line
            raw.append(line)

    good = []
    lk = threading.Lock()

    def check(p):
        result = checkproxy(p)
        if result:
            with lk:
                good.append(result)
                print(f'\rproxy : {len(good)}', end='', flush=True)

    with ThreadPoolExecutor(max_workers=200) as ex:
        list(ex.map(check, raw))

    print()
    pool = good
    return len(good)


def newip():
    try:
        with Controller.from_port(port=tctrl) as ctrl:
            ctrl.authenticate(password=tpass)
            ctrl.signal(Signal.NEWNYM)
            time.sleep(1)
        return True
    except:
        return False


def mksess():
    sess = requests.Session()
    adapter = HTTPAdapter(pool_connections=10, pool_maxsize=50, max_retries=Retry(total=0))
    sess.mount('http://', adapter)
    sess.mount('https://', adapter)
    return sess


def genuser():
    rand = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return f"user_{rand}", f"{rand}@gmail.com", "pass@" + ''.join(random.choices(string.digits, k=6))


def _worker(args):
    salt, chall, maxnum, start, step = args
    for n in range(start, maxnum + 1, step):
        if hashlib.sha256(f"{salt}{n}".encode()).hexdigest() == chall:
            return n
    return None


def solve(challenge):
    salt = challenge['salt']
    chall = challenge['challenge']
    maxnum = challenge['maxnumber']
    found = None

    with ProcessPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(_worker, (salt, chall, maxnum, i, 8)): i for i in range(8)}
        for future in as_completed(futures):
            result = future.result()
            if result is not None:
                found = result
                for f in futures:
                    f.cancel()
                break

    if found is None:
        return None

    payload = {
        "algorithm": challenge['algorithm'],
        "challenge": chall,
        "number": found,
        "salt": salt,
        "signature": challenge['signature'],
        "took": random.randint(80, 250)
    }
    return base64.b64encode(json.dumps(payload).encode()).decode()


def getcsrf(sess, headers):
    px = getproxy()
    try:
        resp = sess.get(host + "/", headers=headers, proxies=px, timeout=15)
        soup = BeautifulSoup(resp.text, 'html.parser')
        meta = soup.find('meta', {'name': 'csrf-token'})
        if meta:
            return meta['content']
        inp = soup.find('input', {'name': '_csrf'})
        if inp:
            return inp['value']
        resp = sess.get(host + "/order", headers=headers, proxies=px, timeout=15)
        soup = BeautifulSoup(resp.text, 'html.parser')
        meta = soup.find('meta', {'name': 'csrf-token'})
        if meta:
            return meta['content']
        inp = soup.find('input', {'name': '_csrf'})
        if inp:
            return inp['value']
    except:
        pass
    return None


def order(sess, service, link):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'Origin': host,
        'Referer': f'{host}/',
        'X-Requested-With': 'XMLHttpRequest'
    }
    csrf = getcsrf(sess, headers)
    if not csrf:
        return False

    data = {
        'OrderForm[category]': service['c'],
        'OrderForm[service]': service['i'],
        'OrderForm[user_name]': '',
        'OrderForm[link]': link,
        'OrderForm[quantity]': service['q'],
        'OrderForm[keywords]': '',
        'OrderForm[comment]': '',
        'OrderForm[mentionUsernames]': '',
        'OrderForm[usernames]': '',
        'OrderForm[usernames_custom]': '',
        'OrderForm[username]': '',
        'OrderForm[mediaUrl]': '',
        'OrderForm[hashtag]': '',
        'OrderForm[hashtags]': '',
        'OrderForm[runs]': '',
        'OrderForm[interval]': '',
        'OrderForm[total_quantity]': '0',
        'OrderForm[posts]': '',
        'OrderForm[old_posts]': '',
        'OrderForm[min]': '',
        'OrderForm[max]': '',
        'OrderForm[delay]': '0',
        'OrderForm[expiry]': '',
        'OrderForm[comment_username]': '',
        'OrderForm[answer_number]': '',
        'OrderForm[email]': '',
        'OrderForm[groups]': '',
        'OrderForm[country]': '',
        'OrderForm[type_of_traffic]': '1',
        'OrderForm[google_keyword]': '',
        'OrderForm[referring_url]': '',
        '_csrf': csrf
    }

    try:
        px = getproxy()
        resp = sess.post(f"{host}/order/create", headers=headers, data=data, proxies=px, allow_redirects=True, timeout=15)
        if resp.status_code == 200:
            return True
    except:
        pass
    return False


def run(service, link):
    global count

    px = getproxy()
    sess = mksess()
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
        'Accept-Language': 'en-US,en;q=0.9'
    }

    try:
        resp = sess.get(f"{host}/signup", headers=headers, proxies=px, timeout=15)
        token = BeautifulSoup(resp.text, 'html.parser').find('input', {'name': '_csrf'})['value']
    except:
        return

    try:
        challenge = sess.get(
            'https://altcha.mypanel.link/v1/challenge',
            params={'apiKey': key},
            headers={**headers, 'Origin': host, 'Referer': f'{host}/signup'},
            timeout=15
        ).json()
    except:
        return

    solved = solve(challenge)
    if not solved:
        return

    try:
        verified = sess.post(
            'https://altcha.mypanel.link/v1/verify',
            params={'apiKey': key},
            headers={**headers, 'content-type': 'application/json', 'Origin': host, 'Referer': f'{host}/signup'},
            json={'payload': solved, 'timeZone': 'Asia/Baghdad'},
            timeout=15
        ).json()
        if not verified.get('verified'):
            return
    except:
        return

    altcha = base64.b64encode(json.dumps(verified).encode()).decode()
    user, email, passwd = genuser()

    try:
        resp = sess.post(
            f"{host}/signup",
            headers={**headers, 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': host, 'Referer': f'{host}/signup', 'Upgrade-Insecure-Requests': '1'},
            data={
                'RegistrationForm[login]': user,
                'RegistrationForm[email]': email,
                'RegistrationForm[password]': passwd,
                'RegistrationForm[password_again]': passwd,
                '_csrf': token,
                'altcha': altcha
            },
            proxies=px,
            allow_redirects=True,
            timeout=15
        )
        if 'signup' in resp.url:
            return
    except:
        return

    if order(sess, service, link):
        with lock:
            count += 1
            print(count)


def worker(service, link):
    while True:
        run(service, link)


def main():
    global mode

    print("1-windows")
    print("2-android")

    while True:
        mc = input("choose : ").strip()
        if mc in ('1', '2'):
            break

    if mc == '2':
        mode = 'proxy'
        path = input("proxy : ").strip()
        total = loadproxies(path)
        if total == 0:
            return

    print("1-telegram-reaction-10")
    print("2-twitter-views-100")
    print("3-telegram-views-10")
    print("4-instagram-views-25")
    print("5-tiktok-views-100")

    while True:
        choice = input("choose : ").strip()
        if choice in services:
            break

    service = services[choice]
    link = input("link : ").strip()
    if not link:
        return

    try:
        threads = int(input("threads : ").strip())
    except:
        threads = 5

    try:
        with ThreadPoolExecutor(max_workers=threads) as pool:
            futures = [pool.submit(worker, service, link) for _ in range(threads)]
            for future in as_completed(futures):
                pass
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()