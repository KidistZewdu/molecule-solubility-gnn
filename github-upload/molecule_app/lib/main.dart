import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';

void main() {
  runApp(const MoleculeApp());
}

class MoleculeApp extends StatelessWidget {
  const MoleculeApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Molecule Solubility',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF176B68),
        ),
        useMaterial3: true,
      ),
      home: const PredictionPage(),
    );
  }
}

class PredictionPage extends StatefulWidget {
  const PredictionPage({super.key});

  @override
  State<PredictionPage> createState() => _PredictionPageState();
}

class _PredictionPageState extends State<PredictionPage> {
  final smilesController = TextEditingController(text: 'CCO');
  final portController = TextEditingController(text: '51723');

  bool loading = false;
  String? result;
  String? error;

  @override
  void dispose() {
    smilesController.dispose();
    portController.dispose();
    super.dispose();
  }

  Future<void> predict() async {
    final smiles = smilesController.text.trim();
    final port = int.tryParse(portController.text.trim());

    if (smiles.isEmpty || port == null || port < 1 || port > 65535) {
      setState(() {
        error = 'Enter a molecule and a valid API port.';
        result = null;
      });
      return;
    }

    setState(() {
      loading = true;
      error = null;
      result = null;
    });

    final client = HttpClient();

    try {
      final uri = Uri.parse('http://127.0.0.1:$port/predict');

      final request = await client
          .postUrl(uri)
          .timeout(const Duration(seconds: 15));

      request.headers.contentType = ContentType.json;
     final payload = utf8.encode(jsonEncode({'smiles': smiles}));
request.contentLength = payload.length;
request.add(payload);

      final response = await request
          .close()
          .timeout(const Duration(seconds: 30));

      final body = await response
          .transform(utf8.decoder)
          .join()
          .timeout(const Duration(seconds: 30));

      if (response.statusCode != 200) {
        throw Exception('The model could not process this molecule.');
      }

      final data = jsonDecode(body) as Map<String, dynamic>;
      final prediction = data['predicted_log_solubility'] as num;

      if (!mounted) return;

      setState(() {
        result = prediction.toStringAsFixed(3);
      });
    } catch (exception) {
      if (!mounted) return;

      setState(() {
       error = 'Connection error: $exception';
      });
    } finally {
      client.close(force: true);

      if (mounted) {
        setState(() {
          loading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Molecule Solubility'),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 500),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Icon(
                    Icons.science_outlined,
                    size: 64,
                    color: Color(0xFF176B68),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Explore molecular solubility',
                    style: Theme.of(context).textTheme.headlineSmall,
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Enter a molecular structure in SMILES format. '
                    'For example, CCO represents ethanol.',
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 28),
                  TextField(
                    controller: smilesController,
                    decoration: const InputDecoration(
                      labelText: 'Molecule SMILES',
                      border: OutlineInputBorder(),
                    ),
                  ),
                  const SizedBox(height: 16),
                  TextField(
                    controller: portController,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(
                      labelText: 'API port',
                      border: OutlineInputBorder(),
                    ),
                  ),
                  const SizedBox(height: 20),
                  FilledButton(
                    onPressed: loading ? null : predict,
                    child: Text(
                      loading ? 'Predicting...' : 'Predict solubility',
                    ),
                  ),
                  const SizedBox(height: 24),
                  if (result != null)
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(20),
                        child: Column(
                          children: [
                            const Text('Predicted log solubility'),
                            const SizedBox(height: 8),
                            Text(
                              result!,
                              style: Theme.of(context)
                                  .textTheme
                                  .headlineMedium,
                            ),
                            const Text('log10(mol/L)'),
                          ],
                        ),
                      ),
                    ),
                  if (error != null)
                    Text(
                      error!,
                      style: TextStyle(
                        color: Theme.of(context).colorScheme.error,
                      ),
                    ),
                  const SizedBox(height: 24),
                  const Text(
                    'Educational model estimate; not a measurement.',
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}