"""
Heleket Payment API Integration
"""
import logging
import requests

logger = logging.getLogger(__name__)


HELEKET_NETWORK_MAP = {
    "TRC20": "trc20",
    "TON": "ton",
    "BEP20": "bep20",
    "ERC20": "erc20"
}


async def get_heleket_wallet_address(api_key: str, network: str) -> dict:
    """Получение адреса кошелька для пополнения через Heleket API"""
    if not api_key:
        return {'success': False, 'error': 'Heleket API key not configured'}
    
    heleket_network = HELEKET_NETWORK_MAP.get(network, "trc20")
    
    # Endpoint для получения адреса: GET /wallet/address
    url = "https://api.heleket.io/api/v1/wallet/address"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    params = {
        "network": heleket_network,
        "currency": "USDT"
    }
    
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=10)
        logger.info(f"Heleket get address response status: {resp.status_code}")
        logger.info(f"Heleket get address response: {resp.text}")
        
        if resp.ok:
            result = resp.json()
            if result.get('success') and result.get('data'):
                wallet_address = result['data'].get('address')
                
                return {
                    'success': True,
                    'wallet_address': wallet_address,
                    'network': network,
                    'currency': 'USDT'
                }
            else:
                return {
                    'success': False,
                    'error': result.get('message', 'Unknown error')
                }
        else:
            return {
                'success': False,
                'error': f"HTTP {resp.status_code}: {resp.text}"
            }
    
    except Exception as e:
        logger.error(f"Error getting Heleket wallet address: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


async def check_heleket_payment(api_key: str, network: str, amount: float) -> dict:
    """Проверка платежа через Heleket API"""
    if not api_key:
        return {'success': False, 'error': 'Heleket API key not configured'}
    
    heleket_network = HELEKET_NETWORK_MAP.get(network, "trc20")
    
    # Endpoint для проверки транзакций: GET /transactions
    url = "https://api.heleket.io/api/v1/transactions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    params = {
        "network": heleket_network,
        "currency": "USDT",
        "limit": 10  # Проверяем последние 10 транзакций
    }
    
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=10)
        logger.info(f"Heleket check payment response status: {resp.status_code}")
        logger.info(f"Heleket check payment response: {resp.text}")
        
        if resp.ok:
            result = resp.json()
            if result.get('success') and result.get('data'):
                transactions = result['data']
                # Ищем транзакцию с нужной суммой
                for tx in transactions:
                    tx_amount = float(tx.get('amount', 0))
                    tx_status = tx.get('status', '')
                    # Проверяем совпадение суммы (с небольшой погрешностью)
                    if abs(tx_amount - amount) < 0.01 and tx_status == 'confirmed':
                        return {
                            'success': True,
                            'status': 'paid',
                            'amount': tx_amount,
                            'tx_hash': tx.get('hash', '')
                        }
                
                return {
                    'success': True,
                    'status': 'pending'
                }
            else:
                return {
                    'success': False,
                    'error': result.get('message', 'Unknown error')
                }
        else:
            return {
                'success': False,
                'error': f"HTTP {resp.status_code}: {resp.text}"
            }
    
    except Exception as e:
        logger.error(f"Error checking Heleket payment: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }

