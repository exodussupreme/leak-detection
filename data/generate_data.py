import numpy as np
import pandas as pd
import argparse
import os
import json

def validate_generated_data(df):
    """Validate the generated data for sanity checks."""
    issues = []

    # Check for required columns
    required_cols = ['peak_frequency', 'signal_energy', 'spectral_entropy', 'envelope_variation', 'pump_state', 'label']
    missing_cols = [c for c in required_cols if c not in df.columns]
    if missing_cols:
        issues.append(f"Missing required columns: {missing_cols}")

    # Validate spectral_entropy bounds (should be 0-1)
    if 'spectral_entropy' in df.columns:
        if df['spectral_entropy'].min() < 0 or df['spectral_entropy'].max() > 1:
            issues.append(f"spectral_entropy out of bounds [0,1]: min={df['spectral_entropy'].min():.3f}, max={df['spectral_entropy'].max():.3f}")

    # Validate envelope_variation bounds
    if 'envelope_variation' in df.columns:
        if df['envelope_variation'].min() < 0:
            issues.append(f"envelope_variation has negative values: min={df['envelope_variation'].min():.3f}")

    # Validate peak_frequency bounds
    if 'peak_frequency' in df.columns:
        if df['peak_frequency'].min() < 0:
            issues.append(f"peak_frequency has negative values: min={df['peak_frequency'].min():.3f}")

    # Validate signal_energy bounds
    if 'signal_energy' in df.columns:
        if df['signal_energy'].min() < 0:
            issues.append(f"signal_energy has negative values: min={df['signal_energy'].min():.3f}")

    # Validate pump_state values
    valid_pump_states = {'off', 'low', 'high'}
    if 'pump_state' in df.columns:
        invalid_states = set(df['pump_state'].unique()) - valid_pump_states
        if invalid_states:
            issues.append(f"Invalid pump_state values: {invalid_states}")

    # Validate label values
    if 'label' in df.columns:
        invalid_labels = set(df['label'].unique()) - {0, 1}
        if invalid_labels:
            issues.append(f"Invalid label values (must be 0 or 1): {invalid_labels}")

    return issues

def generate_synthetic_data(n_samples=2000, random_seed=None):
    """Generate synthetic leak detection dataset.

    Args:
        n_samples: Number of samples to generate
        random_seed: Random seed for reproducibility (None for random seed)

    Returns:
        DataFrame with synthetic sensor data
    """
    # Use provided seed or generate random seed
    if random_seed is not None:
        np.random.seed(random_seed)
    else:
        random_seed = np.random.randint(0, 2**31 - 1)
        np.random.seed(random_seed)

    # Pump states: off, low, high
    pump_states = ['off', 'low', 'high']
    # Assign pump_state randomly with some distribution
    pump_state_idx = np.random.choice([0, 1, 2], size=n_samples, p=[0.2, 0.3, 0.5])
    pump_state = np.array(pump_states)[pump_state_idx]

    # Baseline parameters for healthy pipe (when pump off)
    # These values are calibrated to produce realistic distributions without clipping
    healthy_peak_base = 50.0  # Hz
    healthy_energy_base = 0.5  # RMS amplitude
    healthy_entropy_base = 0.5  # spectral entropy (centered in 0-1 range)
    healthy_envelope_base = 0.3  # envelope variation (centered with margin)

    # Leak parameters - designed to be distinct from pump effects
    # Peak frequency is the KEY leak indicator
    leak_peak_shift = 15.0  # Hz shift when leak present (distinct from pump)
    leak_entropy_increase = 0.3  # spectral entropy increase
    leak_envelope_increase = 0.25  # envelope variation increase
    leak_energy_increase = 0.35  # RMS amplitude increase

    # Noise parameters - calibrated to avoid clipping/zeros
    # Peak frequency: low noise to keep it discriminative
    peak_freq_noise = 2.0      # Hz (reduced from 6.0)
    # Signal energy: moderate noise
    signal_energy_noise = 0.15  # RMS amplitude (reduced from 0.3)
    # Spectral entropy: noise calibrated for 0-1 range
    spectral_entropy_noise = 0.12  # (reduced from 0.3 to avoid clipping)
    # Envelope variation: noise calibrated to avoid zeros
    envelope_variation_noise = 0.10  # (reduced from 0.3 to avoid zeros)

    # Initialize arrays
    peak_frequency = np.zeros(n_samples)
    signal_energy = np.zeros(n_samples)
    spectral_entropy = np.zeros(n_samples)
    envelope_variation = np.zeros(n_samples)
    label = np.zeros(n_samples, dtype=int)  # 0 healthy, 1 leak

    # Determine leak vs healthy (let's make 30% leaks)
    leak_prob = 0.3
    is_leak = np.random.rand(n_samples) < leak_prob
    label[is_leak] = 1

    for i in range(n_samples):
        # Pump state has NO effect on energy, entropy, or envelope (main fix for confounding)
        # Pump state is recorded but should not influence the sensor values
        # Peak frequency is now primarily driven by leak status only

        # Healthy baseline - pump state does not affect these values
        peak = healthy_peak_base
        energy = healthy_energy_base
        entropy = healthy_entropy_base
        envelope = healthy_envelope_base

        if is_leak[i]:
            # Leak modifications
            # Peak frequency shift is ONLY for leak detection - no pump confounding
            peak += leak_peak_shift
            # Add controlled variability within leak class (not double noise)
            peak += np.random.normal(0, 1.5)

            energy += leak_energy_increase + np.random.normal(0, 0.1)
            entropy += leak_entropy_increase + np.random.normal(0, 0.05)
            envelope += leak_envelope_increase + np.random.normal(0, 0.05)
            # Envelope variation has natural variability with leak
            envelope *= np.random.uniform(0.9, 1.2)

        # Add noise to all features ONCE (fixes double noise issue)
        peak += np.random.normal(0, peak_freq_noise)
        energy += np.random.normal(0, signal_energy_noise)
        entropy += np.random.normal(0, spectral_entropy_noise)
        envelope += np.random.normal(0, envelope_variation_noise)

        # Ensure bounds - with calibrated noise, clipping should be minimal
        spectral_entropy[i] = np.clip(entropy, 0.01, 0.99)  # small margin from bounds
        envelope_variation[i] = max(envelope, 0.01)  # minimum positive value
        peak_frequency[i] = max(peak, 0.0)
        signal_energy[i] = max(energy, 0.0)

    # Create DataFrame
    df = pd.DataFrame({
        'peak_frequency': peak_frequency,
        'signal_energy': signal_energy,
        'spectral_entropy': spectral_entropy,
        'envelope_variation': envelope_variation,
        'pump_state': pump_state,
        'label': label
    })

    return df, random_seed

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate synthetic leak detection dataset')
    parser.add_argument('--n-samples', type=int, default=2000, help='Number of samples to generate')
    parser.add_argument('--seed', type=int, default=None, help='Random seed (None for random)')
    parser.add_argument('--output', type=str, default='synthetic_dataset.csv', help='Output file path')
    parser.add_argument('--validate', action='store_true', help='Run validation checks and exit')
    args = parser.parse_args()

    df, actual_seed = generate_synthetic_data(n_samples=args.n_samples, random_seed=args.seed)

    # Save seed to metadata file for reproducibility tracking
    output_dir = os.path.dirname(args.output)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    seed_file = os.path.join(output_dir, 'generation_seeds.json') if output_dir else 'generation_seeds.json'
    seed_info = {}
    if os.path.exists(seed_file):
        with open(seed_file, 'r') as f:
            try:
                seed_info = json.load(f)
            except:
                seed_info = {}
    seed_info[os.path.basename(args.output)] = {'seed': actual_seed, 'n_samples': args.n_samples}
    with open(seed_file, 'w') as f:
        json.dump(seed_info, f, indent=2)

    # Save to CSV
    df.to_csv(args.output, index=False)
    print(f"Dataset saved to {args.output} with shape {df.shape}")
    print(f"Random seed used: {actual_seed}")
    if args.seed is None:
        print("Note: Random seed was not specified - seed has been saved for reproducibility")

    print("\nClass balance:")
    print(df['label'].value_counts())
    print(f"\nProportion leak: {df['label'].mean():.3f}")
    print("\nBasic statistics:")
    print(df.describe())
    print("\nFirst few rows:")
    print(df.head())

    # Run validation
    if args.validate:
        print("\n=== DATA VALIDATION ===")
        issues = validate_generated_data(df)
        if issues:
            print("VALIDATION FAILED:")
            for issue in issues:
                print(f"  - {issue}")
        else:
            print("VALIDATION PASSED: All sanity checks passed")
    else:
        print("\nRun with --validate to perform data sanity checks")