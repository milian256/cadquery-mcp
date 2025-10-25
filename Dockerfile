# Use Miniconda base image
FROM continuumio/miniconda3:latest

# Set working directory
WORKDIR /app

# Set environment variables for HTTP transport
ENV MCP_TRANSPORT=http
ENV MCP_HOST=0.0.0.0
ENV MCP_PORT=8080

# Install system dependencies that conda alone doesn't provide
RUN apt-get update && apt-get install -y \
    curl \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy environment file
COPY environment.yml ./

# Create conda environment from environment.yml
RUN conda env create -f environment.yml && \
    conda clean -afy

# Copy application files
COPY *.py ./

# Create a non-root user for security
RUN useradd --create-home --shell /bin/bash cadquery
RUN chown -R cadquery:cadquery /app
USER cadquery

# Expose the HTTP port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Run the server directly with conda environment
CMD ["/bin/bash", "-c", "source /opt/conda/etc/profile.d/conda.sh && conda activate CADMCP && export PYTHONPATH=/opt/conda/envs/CADMCP/lib/python3.11/site-packages:$PYTHONPATH && echo 'Starting CadQuery MCP server with conda environment CADMCP' && echo 'CadQuery version:' $(python -c 'import cadquery; print(cadquery.__version__)' 2>/dev/null || echo 'Not found') && python cadquery_fastmcp.py --transport http --host 0.0.0.0 --port 8080"]