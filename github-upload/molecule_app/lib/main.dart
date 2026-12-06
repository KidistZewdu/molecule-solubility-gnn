import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';

const ink = Color(0xFF162D36);
const teal = Color(0xFF087F78);

void main() => runApp(const MoleculeApp());

class MoleculeApp extends StatelessWidget {
  const MoleculeApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Molecule Explorer',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(seedColor: teal, surface: Colors.white),
      scaffoldBackgroundColor: const Color(0xFFF3F7F5),
      fontFamily: 'Roboto',
    ),
    home: const PredictionPage(),
  );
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
  String? resultSmiles;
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
        error = 'Enter a SMILES string and a valid server port.';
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
      final request = await client
          .postUrl(Uri.parse('http://127.0.0.1:$port/predict'))
          .timeout(const Duration(seconds: 15));
      request.headers.contentType = ContentType.json;
      final payload = utf8.encode(jsonEncode({'smiles': smiles}));
      request.contentLength = payload.length;
      request.add(payload);
      final response = await request.close().timeout(
        const Duration(seconds: 30),
      );
      final body = await response
          .transform(utf8.decoder)
          .join()
          .timeout(const Duration(seconds: 30));
      if (response.statusCode == 400) {
        throw const FormatException(
          'Check the molecule structure and try again.',
        );
      }
      if (response.statusCode != 200) {
        throw const HttpException('The prediction server returned an error.');
      }
      final data = jsonDecode(body) as Map<String, dynamic>;
      final prediction = data['predicted_log_solubility'] as num;
      if (!mounted) return;
      setState(() {
        result = prediction.toStringAsFixed(3);
        resultSmiles = smiles;
      });
    } on FormatException catch (e) {
      if (mounted) {
        setState(() => error = e.message);
      }
    } catch (_) {
      if (mounted) {
        setState(
          () => error =
              'Could not connect. Start the model server on your computer and check your USB connection.',
        );
      }
    } finally {
      client.close(force: true);
      if (mounted) {
        setState(() => loading = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 22, 20, 32),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 520),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: teal,
                          borderRadius: BorderRadius.circular(14),
                        ),
                        child: const Icon(
                          Icons.biotech_outlined,
                          color: Colors.white,
                        ),
                      ),
                      const SizedBox(width: 12),
                      const Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'MOLECULE EXPLORER',
                              style: TextStyle(
                                color: teal,
                                fontWeight: FontWeight.w800,
                                letterSpacing: 1.4,
                                fontSize: 11,
                              ),
                            ),
                            Text(
                              'Graph-powered science',
                              style: TextStyle(
                                color: ink,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 30),
                  Text(
                    'Explore solubility.',
                    style: theme.textTheme.headlineMedium?.copyWith(
                      color: ink,
                      fontWeight: FontWeight.w800,
                      letterSpacing: -1,
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'See how a graph neural network estimates a molecule’s solubility in water.',
                    style: TextStyle(
                      color: Color(0xFF526B72),
                      height: 1.5,
                      fontSize: 15,
                    ),
                  ),
                  const SizedBox(height: 24),
                  Card(
                    margin: EdgeInsets.zero,
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(22),
                      side: const BorderSide(color: Color(0xFFDDEAE6)),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              const Icon(Icons.hub_outlined, color: teal),
                              const SizedBox(width: 10),
                              Text(
                                'Your molecule',
                                style: theme.textTheme.titleLarge?.copyWith(
                                  color: ink,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 10),
                          const Text(
                            'Enter its structure as a SMILES string, or try an example.',
                            style: TextStyle(
                              color: Color(0xFF526B72),
                              height: 1.4,
                            ),
                          ),
                          const SizedBox(height: 18),
                          TextField(
                            controller: smilesController,
                            enabled: !loading,
                            autocorrect: false,
                            enableSuggestions: false,
                            onChanged: (_) => setState(() {
                              result = null;
                              error = null;
                            }),
                            decoration: InputDecoration(
                              labelText: 'Molecule SMILES',
                              hintText: 'e.g. CCO',
                              prefixIcon: const Icon(Icons.science_outlined),
                              border: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(14),
                              ),
                            ),
                          ),
                          const SizedBox(height: 12),
                          Wrap(
                            spacing: 8,
                            runSpacing: 4,
                            children: [
                              ActionChip(
                                label: const Text('Ethanol · CCO'),
                                onPressed: loading
                                    ? null
                                    : () => setState(() {
                                        smilesController.text = 'CCO';
                                        result = null;
                                        error = null;
                                      }),
                              ),
                              ActionChip(
                                label: const Text('Water · O'),
                                onPressed: loading
                                    ? null
                                    : () => setState(() {
                                        smilesController.text = 'O';
                                        result = null;
                                        error = null;
                                      }),
                              ),
                            ],
                          ),
                          const SizedBox(height: 14),
                          SizedBox(
                            width: double.infinity,
                            child: FilledButton.icon(
                              onPressed: loading ? null : predict,
                              style: FilledButton.styleFrom(
                                backgroundColor: teal,
                                padding: const EdgeInsets.symmetric(
                                  vertical: 17,
                                ),
                                shape: RoundedRectangleBorder(
                                  borderRadius: BorderRadius.circular(14),
                                ),
                              ),
                              icon: Icon(
                                loading
                                    ? Icons.hourglass_top
                                    : Icons.auto_awesome,
                              ),
                              label: Text(
                                loading ? 'Estimating…' : 'Predict solubility',
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  if (error != null) ...[
                    const SizedBox(height: 16),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: const Color(0xFFFFF0ED),
                        borderRadius: BorderRadius.circular(16),
                      ),
                      child: Text(
                        error!,
                        style: const TextStyle(color: Color(0xFF9B3827)),
                      ),
                    ),
                  ],
                  if (result != null) ...[
                    const SizedBox(height: 16),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(22),
                      decoration: BoxDecoration(
                        color: ink,
                        borderRadius: BorderRadius.circular(22),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'MODEL ESTIMATE',
                            style: TextStyle(
                              color: Color(0xFF8FDDD1),
                              fontWeight: FontWeight.w800,
                              letterSpacing: 1.3,
                              fontSize: 11,
                            ),
                          ),
                          const SizedBox(height: 10),
                          Text(
                            result!,
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 38,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                          const Text(
                            'log10(mol/L)',
                            style: TextStyle(color: Color(0xFFBBD2D0)),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            'Molecule: $resultSmiles',
                            style: const TextStyle(color: Color(0xFFD3E8E4)),
                          ),
                        ],
                      ),
                    ),
                  ],
                  const SizedBox(height: 18),
                  ExpansionTile(
                    tilePadding: EdgeInsets.zero,
                    title: const Text(
                      'Connection settings',
                      style: TextStyle(color: ink, fontWeight: FontWeight.w700),
                    ),
                    subtitle: const Text('For the local laptop and USB demo'),
                    children: [
                      TextField(
                        controller: portController,
                        enabled: !loading,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Server port',
                          border: OutlineInputBorder(),
                        ),
                      ),
                      const SizedBox(height: 12),
                    ],
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'For learning and exploration. Predictions are estimates, not laboratory measurements.',
                    style: TextStyle(
                      color: Color(0xFF627A80),
                      height: 1.5,
                      fontSize: 12,
                    ),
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
