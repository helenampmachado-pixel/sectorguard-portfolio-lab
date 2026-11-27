"""Live API checkpoint review for the fixed official case (not a substitute for same-input parity)."""
import model as m
import analytics as a

if __name__=='__main__':
    prices, returns, rf = m.load_market_data()
    official = m.run_scenario(returns,rf,20,10,10000)
    checks=a.checkpoint_table(official)
    print(checks.to_string(index=False))
    print('Input fingerprint:',a.fingerprint(prices,rf))
    if not checks['Check'].eq('Match').all():
        raise SystemExit('Review checkpoint differences against a fresh notebook run on identical API inputs. Do not change the strategy or substitute checkpoint values.')
    print(f'PASS: all {len(checks)} rounded historical metric checkpoints match.')
