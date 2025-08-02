"""
PDB Chain Splitter
Splits a PDB file into separate files based on user-selected chains.
"""

import sys
import os
from collections import defaultdict

def read_pdb_file(filename):
    """Read PDB file and return lines grouped by chain."""
    chains = defaultdict(list)
    header_lines = []
    
    try:
        with open(filename, 'r') as f:
            for line in f:
                if line.startswith(('ATOM', 'HETATM')):
                    chain_id = line[21]
                    chains[chain_id].append(line)
                elif line.startswith('TER'):
                    # TER lines belong to the previous chain
                    if line[21] != ' ':
                        chain_id = line[21]
                        chains[chain_id].append(line)
                else:
                    # Keep header information
                    header_lines.append(line)
    
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    
    return chains, header_lines

def write_pdb_file(filename, header_lines, chain_lines):
    """Write a PDB file with specified chains."""
    try:
        with open(filename, 'w') as f:
            # Write header
            for line in header_lines:
                if not line.startswith('END'):
                    f.write(line)
            
            # Write chain data
            for line in chain_lines:
                f.write(line)
            
            # Write END
            f.write('END\n')
            
    except Exception as e:
        print(f"Error writing file '{filename}': {e}")
        return False
    
    return True

def get_user_input(prompt, valid_options=None):
    """Get user input with optional validation."""
    while True:
        response = input(prompt).strip()
        if valid_options is None:
            return response
        elif response in valid_options:
            return response
        else:
            print(f"Invalid input. Please choose from: {', '.join(valid_options)}")

def main():
    # Get PDB filename
    if len(sys.argv) > 1:
        pdb_filename = sys.argv[1]
    else:
        pdb_filename = input("Enter PDB filename: ").strip()
    
    # Read PDB file
    print(f"\nReading PDB file: {pdb_filename}")
    chains, header_lines = read_pdb_file(pdb_filename)
    
    if not chains:
        print("No chains found in the PDB file.")
        sys.exit(1)
    
    # Display available chains
    available_chains = sorted(chains.keys())
    print(f"\nAvailable chains: {', '.join(available_chains)}")
    print(f"Total chains found: {len(available_chains)}")
    
    # Get number of output files
    while True:
        try:
            num_files = int(input("\nHow many output files do you want to create? "))
            if num_files < 1:
                print("Please enter a positive number.")
            else:
                break
        except ValueError:
            print("Please enter a valid number.")
    
    # Process each output file
    used_chains = set()
    
    for i in range(1, num_files + 1):
        print(f"\n--- Output File {i} ---")
        
        # Get chains for this file
        remaining_chains = [c for c in available_chains if c not in used_chains]
        
        if not remaining_chains:
            print("No more chains available.")
            break
        
        print(f"Available chains: {', '.join(remaining_chains)}")
        
        selected_chains = []
        while True:
            chain_input = input(f"Enter chains for file {i} (comma-separated, or 'done' to finish): ").strip()
            
            if chain_input.lower() == 'done':
                break
            
            # Parse comma-separated chains
            input_chains = [c.strip().upper() for c in chain_input.split(',')]
            
            # Validate chains
            invalid_chains = [c for c in input_chains if c not in remaining_chains]
            if invalid_chains:
                print(f"Invalid or already used chains: {', '.join(invalid_chains)}")
                continue
            
            selected_chains = input_chains
            break
        
        if not selected_chains:
            print("No chains selected for this file. Skipping.")
            continue
        
        # Get output filename
        default_name = f"{os.path.splitext(pdb_filename)[0]}_{''.join(selected_chains)}.pdb"
        filename = input(f"Enter output filename (default: {default_name}): ").strip()
        if not filename:
            filename = default_name
        
        # Collect lines for selected chains
        output_lines = []
        for chain in selected_chains:
            output_lines.extend(chains[chain])
            used_chains.add(chain)
        
        # Write output file
        if write_pdb_file(filename, header_lines, output_lines):
            print(f"Successfully wrote {filename} with chain(s): {', '.join(selected_chains)}")
        else:
            print(f"Failed to write {filename}")
    
    # Report unused chains
    unused_chains = [c for c in available_chains if c not in used_chains]
    if unused_chains:
        print(f"\nUnused chains: {', '.join(unused_chains)}")
    
    print("\nDone!")

if __name__ == "__main__":
    main()