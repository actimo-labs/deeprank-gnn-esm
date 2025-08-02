import os
import sys

def split_pdb_by_chain(pdb_input):
    """
    Split a PDB file by chain without using external tools.
    Returns a dictionary with chainID as key and list of lines as value.
    """
    chains = {}
    
    with open(pdb_input, 'r') as f:
        for line in f:
            if line.startswith(('ATOM', 'HETATM')):
                chainID = line[21]
                if chainID not in chains:
                    chains[chainID] = []
                chains[chainID].append(line)
            elif line.startswith(('HEADER', 'TITLE', 'COMPND', 'SOURCE', 'KEYWDS', 
                                 'EXPDTA', 'AUTHOR', 'REVDAT', 'JRNL', 'REMARK')):
                # Add header lines to all chains
                for chain_list in chains.values():
                    if line not in chain_list:
                        chain_list.insert(-len([l for l in chain_list if l.startswith(('ATOM', 'HETATM'))]), line)
                # If no chains exist yet, store in a temporary list
                if not chains:
                    if not hasattr(split_pdb_by_chain, 'header_lines'):
                        split_pdb_by_chain.header_lines = []
                    split_pdb_by_chain.header_lines.append(line)
    
    # Add header lines to chains if they were collected before chains were found
    if hasattr(split_pdb_by_chain, 'header_lines'):
        for chainID in chains:
            chains[chainID] = split_pdb_by_chain.header_lines + chains[chainID]
        delattr(split_pdb_by_chain, 'header_lines')
    
    return chains

def write_chain_to_file(chain_lines, output_file):
    """Write chain lines to a PDB file."""
    with open(output_file, 'w') as f:
        for line in chain_lines:
            f.write(line)
        f.write('END\n')

def renumber_residues_in_file(input_file, output_file, start_res=1):
    """
    Renumber residues in a PDB file starting from start_res.
    This replaces the functionality of pdb_reres.
    """
    with open(input_file, 'r') as f:
        lines = f.readlines()
    
    current_res_num = None
    new_res_num = start_res - 1
    
    with open(output_file, 'w') as f:
        for line in lines:
            if line.startswith(('ATOM', 'HETATM')):
                # Extract current residue number
                res_num = int(line[22:26].strip())
                
                # If we encounter a new residue, increment our counter
                if res_num != current_res_num:
                    current_res_num = res_num
                    new_res_num += 1
                
                # Replace the residue number in the line
                new_line = line[:22] + f'{new_res_num:4d}' + line[26:]
                f.write(new_line)
            else:
                f.write(line)

def merge_pdb_files(input_files, output_file):
    """
    Merge multiple PDB files into one.
    This replaces the functionality of pdb_merge.
    """
    with open(output_file, 'w') as outf:
        for i, input_file in enumerate(input_files):
            with open(input_file, 'r') as inf:
                lines = inf.readlines()
                
                # Skip header lines for files after the first one
                if i > 0:
                    lines = [line for line in lines if line.startswith(('ATOM', 'HETATM'))]
                
                # Write all lines except 'END'
                for line in lines:
                    if not line.startswith('END'):
                        outf.write(line)
        
        # Add final END statement
        outf.write('END\n')

def renumber_res(pdb_input, output_dir, start_res=1):
    # Get all chainIDs from the pdb file and split by chain
    print(f"Processing PDB file: {pdb_input}")
    
    try:
        chains_data = split_pdb_by_chain(pdb_input)
        chainIDs = list(chains_data.keys())
        
        if not chainIDs:
            print("No chains found in the PDB file!")
            return
            
        print(f"Found chains: {chainIDs}")
        
        # Get the directory and basename of input file
        input_dir = os.path.dirname(pdb_input)
        input_basename = os.path.basename(pdb_input)
        
        # Process each chain
        all_outputs = []
        temp_chain_files = []
        
        for chainID in chainIDs:
            # Create temporary chain file
            chain_file = os.path.join(input_dir, input_basename.replace('.pdb', f'_{chainID}.pdb'))
            temp_chain_files.append(chain_file)
            
            # Write chain to temporary file
            write_chain_to_file(chains_data[chainID], chain_file)
            print(f"Created temporary chain file: {chain_file}")
            
            # Create renumbered output file
            renumbered_file = chain_file.replace('.pdb', '_renumbered.pdb')
            all_outputs.append(renumbered_file)
            
            # Renumber the chain
            print(f"Renumbering chain {chainID} starting from residue {start_res}")
            renumber_residues_in_file(chain_file, renumbered_file, start_res)
        
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        # Merge all renumbered chains into final output
        final_output = os.path.join(output_dir, input_basename)
        sorted_outputs = sorted(all_outputs)
        
        print(f"Merging renumbered chains into: {final_output}")
        merge_pdb_files(sorted_outputs, final_output)
        
        # Clean up temporary files
        temp_files = temp_chain_files + all_outputs
        for temp_file in temp_files:
            if os.path.exists(temp_file):
                os.remove(temp_file)
        
        print(f"Successfully created renumbered PDB: {final_output}")
        print("Temporary files cleaned up.")
        
    except Exception as e:
        print(f"Error processing PDB file: {e}")
        return

def show_help():
    print("""
    Usage: python script_name.py PDB_INPUT_FILE START_RESIDUE_NUMBER OUTPUT_DIR

    Description:
    This script renumbers the residue IDs in a PDB file starting from a specified residue number.
    The script handles PDB files with multiple chains, splits them internally, renumbers each
    chain, and merges them back together. No external tools required.

    Arguments:
    PDB_INPUT_FILE      - Path to input PDB file (e.g., ./data/output/8ek5_ag.pdb)
    START_RESIDUE_NUMBER - Starting residue number for renumbering (e.g., 1)
    OUTPUT_DIR          - Directory where final merged file will be saved

    Example:
    python script_name.py ./data/output/8ek5_ag.pdb 1 ./results

    This will:
    1. Split chains A and C from './data/output/8ek5_ag.pdb' internally
    2. Renumber each chain starting from residue 1
    3. Merge the renumbered chains back together
    4. Save the final result as './results/8ek5_ag.pdb'
    5. Clean up all temporary files
    """)

if __name__ == '__main__':
    if len(sys.argv) != 4:
        show_help()
    else:
        pdb_input = sys.argv[1]
        start_res = int(sys.argv[2])
        output_dir = sys.argv[3]
        
        if not os.path.exists(pdb_input):
            print(f"Error: Input file '{pdb_input}' does not exist!")
            sys.exit(1)
            
        renumber_res(pdb_input, output_dir, start_res)